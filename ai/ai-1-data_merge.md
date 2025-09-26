코드 전체 흐름

이 코드는 DART 재무 지표 데이터를 전처리하는 스크립트입니다. corp_name 열을 drop하고, 데이터가 idx_group이라는 기준('activity', 'growth' 등)에 따라 한 분기(quarter)당 4개의 행으로 나뉘어 있는 것을 하나의 행으로 병합하는 것이 주된 목적입니다.

단계별 코드 해석
1. 파일 읽기 및 초기 설정

Python
import pandas as pd

def preprocess_dart_data():
    input_file = 'sample-dart_indicators_wide.csv'
    output_file = 'merged-sample-dart_indicators_wide.csv'

    print(f"Reading {input_file}...")
    df = pd.read_csv(input_file)

    print(f"Original shape: {df.shape}")
    print(f"Columns: {df.columns.tolist()[:10]}...")
import pandas as pd: 데이터 분석 라이브러리인 Pandas를 pd라는 이름으로 가져옵니다.

input_file, output_file: 읽어올 원본 파일과 저장할 결과 파일의 이름을 변수로 지정합니다.

pd.read_csv(input_file): input_file에 지정된 CSV 파일을 읽어와 df라는 DataFrame 객체(표 형태의 데이터 구조)로 만듭니다.

df.shape, df.columns: 읽어온 데이터의 행/열 개수와 상위 10개 컬럼 이름을 출력하여 원본 데이터의 구조를 확인합니다.

2. 불필요한 컬럼 삭제

Python
print("\n1. Dropping 'corp_name' column...")
df = df.drop('corp_name', axis=1)
print(f"Shape after dropping corp_name: {df.shape}")
df.drop('corp_name', axis=1): 데이터에서 corp_name(회사명) 컬럼을 삭제합니다. stock_code(종목 코드)만으로도 회사를 식별할 수 있기 때문에 중복되는 정보를 제거하는 과정입니다. axis=1은 열을 기준으로 삭제하라는 의미입니다.

3. 데이터 무결성 검사 (핵심 로직)

Python
print("\n2. Checking data integrity...")
# ... (중략) ...
for indicator in indicator_columns:
    non_null_groups = []
    for group in ['activity', 'growth', 'profitability', 'stability']:
        group_data = df[df['idx_group'] == group][indicator]
        if group_data.notna().any():
            non_null_groups.append(group)
    
    if len(non_null_groups) > 1:
        problematic_indicators.append((indicator, non_null_groups))
# ... (중략) ...
이 부분은 데이터 병합 전 오류를 방지하기 위한 매우 중요한 안전장치입니다.

목표: 하나의 재무 지표(예: '매출액')가 여러 idx_group(예: 'growth'와 'profitability' 모두)에 동시에 값을 가지고 있는지 확인합니다. 만약 그렇다면, 나중에 4개 행을 하나로 합칠 때 어떤 값을 선택해야 할지 모호해지므로 병합을 중단해야 합니다.

동작 방식:

indicator_columns: 식별용 컬럼(stock_code 등)을 제외한 모든 재무 지표 컬럼의 목록을 만듭니다.

첫 번째 for 루프: 모든 재무 지표를 하나씩 순회합니다.

두 번째 for 루프: 각 재무 지표에 대해 4개의 idx_group을 하나씩 확인합니다.

if group_data.notna().any(): 해당 그룹(예: 'activity')에서 해당 지표(예: '매출액')의 값이 하나라도 존재하면(Null이 아니면), non_null_groups 리스트에 그 그룹의 이름을 추가합니다.

if len(non_null_groups) > 1: 한 지표의 검사가 끝났을 때, non_null_groups 리스트에 이름이 2개 이상 들어있다면, 그 지표는 여러 그룹에 속해있다는 의미이므로 problematic_indicators에 기록합니다.

결과:

problematic_indicators에 문제가 된 지표가 있으면, 목록을 출력하고 프로그램을 중단시킵니다.

문제가 없으면 검사가 통과되었음을 알리고 다음 단계로 진행합니다.

4. 행 병합 (Aggregation)

Python
print("\n3. All indicators are properly mapped. Proceeding with merge...")
# ... (중략) ...
grouped = df.groupby(['stock_code', 'bsns_year', 'quarter_label'])

agg_dict = {col: 'max' for col in indicator_columns}

merged_df = grouped.agg(agg_dict).reset_index()
df.groupby(...): stock_code(회사), bsns_year(연도), quarter_label(분기)을 기준으로 데이터를 그룹으로 묶습니다. 이렇게 하면 특정 회사의 특정 분기에 해당하는 4개 행(idx_group 별)이 하나의 그룹이 됩니다.

agg_dict = {col: 'max' ...}: 각 그룹 내에서 재무 지표 컬럼들의 값을 어떻게 합칠지 규칙을 정합니다. 여기서는 'max'(최댓값)를 사용합니다.

grouped.agg(agg_dict): 위에서 만든 그룹과 규칙을 적용하여 병합을 실행합니다.

'max'가 동작하는 이유: 앞선 무결성 검사를 통과했기 때문에, 각 그룹(4개 행)의 특정 지표 컬럼에는 값이 있는 행이 단 하나뿐이고 나머지는 모두 Null입니다. 따라서 max 함수는 자연스럽게 그 하나뿐인 실제 값을 선택하게 됩니다.

.reset_index(): 그룹의 기준이었던 stock_code 등을 다시 일반 컬럼으로 되돌려 완전한 형태의 DataFrame을 만듭니다.

5. 결과 검증 및 저장

Python
# ... (중략) ...
original_quarters = df[['stock_code', 'bsns_year', 'quarter_label']].drop_duplicates()
expected_rows = len(original_quarters) // 4

if len(merged_df) == expected_rows:
    # ... (성공 메시지) ...
else:
    # ... (경고 메시지) ...

merged_df.to_csv(output_file, index=False)
# ... (중략) ...
print(merged_df.head(3))
결과 검증: 병합이 올바르게 되었는지 확인하는 단계입니다.

drop_duplicates(): 원본 데이터에서 고유한 분기(회사-연도-분기 조합)의 개수를 셉니다.

expected_rows = ... // 4: 고유 분기의 수를 4로 나눕니다. 이 로직은 "모든 분기는 정확히 4개의 idx_group 행을 가졌을 것이다"라는 가정하에 기대되는 결과 행의 수를 계산합니다.

if len(merged_df) == expected_rows: 실제 병합된 행의 수와 기대치를 비교하여 성공 또는 경고 메시지를 출력합니다.

결과 저장 및 출력:

merged_df.to_csv(...): 최종 결과를 output_file로 지정된 CSV 파일에 저장합니다. index=False는 불필요한 행 번호를 저장하지 않도록 하는 옵션입니다.

merged_df.head(3): 작업이 끝난 후, 결과 데이터의 첫 3개 행을 샘플로 보여줍니다.

이처럼 작성하신 코드는 데이터의 정합성을 먼저 철저히 검증한 후, 안전하게 데이터를 원하는 형태로 가공하는 매우 체계적이고 안정적인 로직을 가지고 있습니다.
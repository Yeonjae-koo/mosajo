'''
이 코드는 DART 재무 지표 데이터를 전처리하는 스크립트입니다. 
corp_name 열을 drop하고, 데이터가 idx_group이라는 기준('activity', 'growth' 등)에 따라 한 분기(quarter)당 4개의 행으로 나뉘어 있는 것을 하나의 행으로 병합하는 것이 주된 목적입니다.
'''

import pandas as pd

def preprocess_dart_data():
    input_file = 'sample-dart_indicators_wide.csv'
    output_file = 'merged-sample-dart_indicators_wide.csv'

    print(f"파일 {input_file}을(를) 읽는 중...")
    df = pd.read_csv(input_file, dtype={'stock_code': str})

    print(f"원본 형태: {df.shape}")
    print(f"컬럼: {df.columns.tolist()[:10]}...")

    print("\n1. 'corp_name' 컬럼을 제거합니다...")
    df = df.drop('corp_name', axis=1)
    print(f"'corp_name' 제거 후 형태: {df.shape}")

    print("\n2. 데이터 무결성 점검...")
    print("2-1. 각 지표가 정확히 하나의 idx_group에만 속하는지 확인...")

    indicator_columns = [col for col in df.columns
                        if col not in ['stock_code', 'bsns_year', 'quarter_label', 'idx_group']]

    problematic_indicators = []

    for indicator in indicator_columns:
        non_null_groups = []
        for group in ['activity', 'growth', 'profitability', 'stability']:
            group_data = df[df['idx_group'] == group][indicator]
            if group_data.notna().any():
                non_null_groups.append(group)

        if len(non_null_groups) > 1:
            problematic_indicators.append((indicator, non_null_groups))

    if problematic_indicators:
        print("\n2-2. 문제 지표 발견(여러 idx_group에 나타남):")
        for indicator, groups in problematic_indicators:
            print(f"  - {indicator}: 다음 그룹에 나타남 - {', '.join(groups)}")
        print("\n데이터 무결성 문제로 병합을 진행할 수 없습니다.")
        return
    else:
        print("\n2-2. 문제 지표 없음. 모든 지표가 정확히 하나의 idx_group에만 속합니다.")

    print("\n3. 모든 지표 매핑이 정상입니다. 병합을 진행합니다...")

    print("한 분기당 4개 행(activity, growth, profitability, stability)을 1개 행으로 병합합니다...")

    # stock_code, bsns_year, quarter_label로 그룹화
    grouped = df.groupby(['stock_code', 'bsns_year', 'quarter_label'])

    # 각 지표 컬럼은 해당 idx_group에서만 값이 있으므로 최대값(max)으로 집계
    agg_dict = {col: 'max' for col in indicator_columns}

    merged_df = grouped.agg(agg_dict).reset_index()

    print(f"병합 후 형태: {merged_df.shape}")

    # 병합 결과 검증
    original_quarters = df[['stock_code', 'bsns_year', 'quarter_label']].drop_duplicates()
    expected_rows = len(original_quarters) // 4  # 4개의 idx_group이 있었으므로 4로 나눈 값이 기대 행 수

    if len(merged_df) == expected_rows:
        print(f"\n병합 성공! {len(df)}행에서 {len(merged_df)}행으로 줄었습니다.")
        print(f"이제 각 분기는 4행 대신 1행입니다.")
    else:
        print(f"\n경고: 기대 행 수는 {expected_rows}였지만 실제는 {len(merged_df)}입니다.")

    print(f"\n4. 병합된 데이터를 {output_file}에 저장합니다...")
    merged_df.to_csv(output_file, index=False)
    print(f"{output_file} 저장 완료")

    print("\n4. 병합이 성공적으로 완료되었습니다!")
    print(f"최종 형태: {merged_df.shape}")
    print(f"샘플 데이터(상위 3행):")
    print(merged_df.head(3))

    return merged_df

if __name__ == "__main__":
    preprocess_dart_data()


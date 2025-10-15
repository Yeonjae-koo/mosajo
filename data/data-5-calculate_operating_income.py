import pandas as pd
import os

# CSV 파일 경로
csv_file_path = './financial_data.csv'

# CSV 파일 읽기
df = pd.read_csv(csv_file_path)

print(f"전체 데이터 수: {len(df)}")

# operating_income이 비어있고, revenue, cost_sold, expenses가 모두 있는 행 찾기
mask = (
    (df['operating_income'].isna() | (df['operating_income'] == '')) &
    df['revenue'].notna() &
    df['cost_sold'].notna() &
    df['expenses'].notna()
)

rows_to_update = df[mask].index.tolist()
print(f"계산 대상 행 수: {len(rows_to_update)}")

if len(rows_to_update) == 0:
    print("계산할 데이터가 없습니다.")
    exit()

# 기업별로 그룹화하여 처리
companies = df.loc[rows_to_update, 'company_name'].unique()
print(f"계산 대상 기업 수: {len(companies)}")

# 처리된 기업 수 카운트
processed_count = 0

for company in companies:
    # 해당 기업의 계산 대상 행들
    company_mask = (df['company_name'] == company) & mask
    company_rows = df[company_mask].index.tolist()

    if len(company_rows) == 0:
        continue

    # operating_income 계산: revenue - cost_sold - expenses
    for idx in company_rows:
        revenue = df.loc[idx, 'revenue']
        cost_sold = df.loc[idx, 'cost_sold']
        expenses = df.loc[idx, 'expenses']

        operating_income = revenue - cost_sold - expenses
        df.loc[idx, 'operating_income'] = operating_income

    # 한 기업 처리 완료 후 CSV에 저장
    df.to_csv(csv_file_path, index=False, encoding='utf-8-sig')

    processed_count += 1
    print(f"[{processed_count}/{len(companies)}] {company}: {len(company_rows)}개 행 계산 완료 및 저장")

print("\n모든 계산이 완료되었습니다.")
print(f"파일 저장 위치: {os.path.abspath(csv_file_path)}")
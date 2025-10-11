import pandas as pd
import numpy as np
from pathlib import Path

# 파일 경로 설정
csv_path = Path(__file__).parent / "financial_data.csv"

# CSV 파일 읽기
print(f"Reading CSV file: {csv_path}")
df = pd.read_csv(csv_path)

print(f"Total rows: {len(df)}")
print(f"Total companies: {df['company_name'].nunique()}")

# 각 회사별로 그룹화
companies = df['company_name'].unique()

# 이미 계산된 회사 확인 함수
def is_company_calculated(company_df):
    """회사의 모든 행에서 계산 가능한 행이 이미 계산되었는지 확인"""
    # operating_margin, roe, debt_ratio 중 하나라도 값이 있으면 계산된 것으로 간주
    calculated_rows = company_df[
        (company_df['operating_margin'].notna()) |
        (company_df['roe'].notna()) |
        (company_df['debt_ratio'].notna()) |
        (company_df['revenue_growth'].notna())
    ]

    # 계산 가능한 행 수 확인
    calculable_rows = company_df[
        (company_df['revenue'].notna()) |
        (company_df['total_equity'].notna()) |
        (company_df['total_liabilities'].notna())
    ]

    # 계산 가능한 행이 있고, 그 중 일부라도 계산되었으면 True
    return len(calculated_rows) > 0 and len(calculable_rows) > 0

# 각 회사별로 처리
for idx, company_name in enumerate(companies, 1):
    print(f"\n[{idx}/{len(companies)}] Processing: {company_name}")

    # 해당 회사의 데이터 추출
    company_mask = df['company_name'] == company_name
    company_df = df[company_mask].copy()

    # 이미 계산된 회사인지 확인
    if is_company_calculated(company_df):
        print(f"  ⏭️  Skipping - already calculated")
        continue

    calculated_count = 0
    skipped_count = 0

    # 각 행에 대해 계산 수행
    for row_idx in company_df.index:
        row = df.loc[row_idx]

        # operating_margin 계산
        if pd.notna(row['operating_income']) and pd.notna(row['revenue']) and row['revenue'] != 0:
            df.at[row_idx, 'operating_margin'] = (row['operating_income'] / row['revenue']) * 100

        # roe 계산
        if pd.notna(row['net_income']) and pd.notna(row['total_equity']) and row['total_equity'] != 0:
            df.at[row_idx, 'roe'] = (row['net_income'] / row['total_equity']) * 100

        # debt_ratio 계산
        if pd.notna(row['total_liabilities']) and pd.notna(row['total_equity']) and row['total_equity'] != 0:
            df.at[row_idx, 'debt_ratio'] = (row['total_liabilities'] / row['total_equity']) * 100

        # revenue_growth 계산
        if pd.notna(row['revenue']) and pd.notna(row['revenue_prev']) and row['revenue_prev'] != 0:
            df.at[row_idx, 'revenue_growth'] = ((row['revenue'] - row['revenue_prev']) / row['revenue_prev']) * 100

        # 계산 여부 체크
        if pd.notna(df.at[row_idx, 'operating_margin']) or pd.notna(df.at[row_idx, 'roe']) or \
           pd.notna(df.at[row_idx, 'debt_ratio']) or pd.notna(df.at[row_idx, 'revenue_growth']):
            calculated_count += 1
        else:
            skipped_count += 1

    # 회사별로 즉시 저장
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"  ✅ Saved - Calculated: {calculated_count}, Skipped: {skipped_count}")

print(f"\n{'='*60}")
print(f"✅ All calculations completed!")
print(f"📁 Results saved to: {csv_path}")
print(f"{'='*60}")

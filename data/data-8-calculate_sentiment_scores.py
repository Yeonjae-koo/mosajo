import pandas as pd
import os
from datetime import datetime
from pathlib import Path
import numpy as np

def get_quarter_from_date(date_str, year):
    """
    날짜 문자열을 받아서 해당하는 분기를 반환
    분기 구간:
    - 1Q: 4/1~5/15
    - 2Q: 5/16~8/14
    - 3Q: 8/15~11/15
    - 4Q: 11/16~3/31 (다음 해 3월 31일까지)
    """
    try:
        # 날짜 파싱 (다양한 형식 지원)
        if isinstance(date_str, str):
            # "Tue, 11 Apr 2023 07:00:00 GMT" 형식 처리
            date = pd.to_datetime(date_str)
        else:
            date = pd.to_datetime(date_str)

        month = date.month
        day = date.day
        news_year = date.year

        # 분기 판단
        if (month == 4 and day >= 1) or (month == 5 and day <= 15):
            quarter = 'Q1'
            fiscal_year = news_year
        elif (month == 5 and day >= 16) or month in [6, 7] or (month == 8 and day <= 14):
            quarter = 'Q2'
            fiscal_year = news_year
        elif (month == 8 and day >= 15) or month in [9, 10] or (month == 11 and day <= 15):
            quarter = 'Q3'
            fiscal_year = news_year
        elif (month == 11 and day >= 16) or month == 12:
            quarter = 'Q4'
            fiscal_year = news_year
        elif month in [1, 2, 3]:
            quarter = 'Q4'
            fiscal_year = news_year - 1  # 전년도 Q4
        else:
            return None, None

        return fiscal_year, quarter
    except Exception as e:
        print(f"날짜 파싱 오류: {date_str}, 오류: {e}")
        return None, None

def calculate_sentiment_for_company(news_df, company_name, year, quarter):
    """특정 회사의 특정 연도/분기에 대한 sentiment_score 합계 계산"""
    total_score = 0.0
    count = 0

    for idx, row in news_df.iterrows():
        fiscal_year, fiscal_quarter = get_quarter_from_date(row['published date'], year)

        if fiscal_year == year and fiscal_quarter == quarter:
            score = row.get('sentiment_score', 0)
            if pd.notna(score):
                total_score += float(score)
                count += 1

    return total_score, count

def main():
    # 경로 설정
    financial_data_path = './data/financial_data.csv'
    news_folder = './data/news/after/'

    print("financial_data.csv 로딩 중...")
    df = pd.read_csv(financial_data_path)

    # total_sentiment_score 컬럼이 없으면 생성
    if 'total_sentiment_score' not in df.columns:
        df['total_sentiment_score'] = np.nan

    # 뉴스 파일 리스트 가져오기
    news_files = [f for f in os.listdir(news_folder) if f.endswith('.csv')]
    print(f"총 {len(news_files)}개의 뉴스 파일 발견")

    # 회사명별로 그룹화
    companies = df['company_name'].unique()
    total_companies = len(companies)

    for idx, company in enumerate(companies, 1):
        print(f"\n[{idx}/{total_companies}] {company} 처리 중...")

        # 해당 회사의 뉴스 파일 찾기
        news_file = None
        for nf in news_files:
            # 파일명에서 회사명 추출: news_sentiment_analysis-{회사명}.csv
            file_company_name = nf.replace('news_sentiment_analysis-', '').replace('.csv', '')
            if file_company_name == company:
                news_file = nf
                break

        if not news_file:
            print(f"  ⚠ {company}의 뉴스 파일을 찾을 수 없습니다. 건너뜁니다.")
            continue

        # 뉴스 데이터 로드
        try:
            news_df = pd.read_csv(os.path.join(news_folder, news_file))
            print(f"  뉴스 파일 로드: {news_file} ({len(news_df)}건)")
        except Exception as e:
            print(f"  ⚠ {news_file} 로드 실패: {e}")
            continue

        # 해당 회사의 모든 행 처리
        company_rows = df[df['company_name'] == company]

        for row_idx, row in company_rows.iterrows():
            year = row['year']
            quarter = row['quarter']

            # 이미 값이 있으면 스킵 (재개 시)
            if pd.notna(row['total_sentiment_score']):
                print(f"  {year} {quarter}: 이미 계산됨 (값: {row['total_sentiment_score']}), 건너뜀")
                continue

            # sentiment_score 합계 계산
            total_score, count = calculate_sentiment_for_company(news_df, company, year, quarter)

            # 값 업데이트
            df.at[row_idx, 'total_sentiment_score'] = total_score
            print(f"  {year} {quarter}: sentiment_score 합계 = {total_score:.4f} ({count}건의 뉴스)")

        # 한 회사 처리 완료 후 저장 (중간 저장)
        print(f"  💾 {company} 처리 완료, CSV 저장 중...")
        df.to_csv(financial_data_path, index=False, encoding='utf-8-sig')
        print(f"  ✓ 저장 완료")

    print("\n" + "="*50)
    print("모든 회사의 sentiment score 계산 완료!")
    print(f"결과가 {financial_data_path}에 저장되었습니다.")
    print("="*50)

if __name__ == "__main__":
    main()
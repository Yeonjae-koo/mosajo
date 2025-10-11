#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DART API를 활용한 전년 동기 매출액(revenue_prev) 수집 스크립트
- 대상: financial_data.csv의 모든 기업
- 수집 방법: 각 row의 (year, quarter)에 대해 전년 동기(year-1, quarter) revenue를 수집
- 특징: 중단 후 재시작 가능, 기업별 즉시 저장
"""

import os
import sys
import requests
import pandas as pd
import numpy as np
from datetime import datetime
import time
from dotenv import load_dotenv
from typing import Dict, List, Optional
import json

# 환경변수 로드
load_dotenv('.env.local')

# API 키 가져오기
API_KEY = os.getenv('DART_API_KEY')

if not API_KEY:
    print("Error: DART_API_KEY not found in .env.local")
    print("Please add DART_API_KEY=your_api_key in .env.local file")
    sys.exit(1)

# 파일 경로
INPUT_FILE = 'financial_data.csv'
OUTPUT_FILE = 'financial_data.csv'

# 보고서 코드 매핑
REPORT_CODES = {
    'Q1': '11013',  # 1분기보고서
    'Q2': '11012',  # 반기보고서
    'Q3': '11014',  # 3분기보고서
    'Q4': '11011'   # 사업보고서
}

class DARTRevenuePrevCollector:
    def __init__(self):
        self.api_key = API_KEY
        self.retry_count = 3
        self.delay = 0.5  # API 호출 간격

    def get_financial_statements(self, corp_code: str, year: int, report_code: str) -> Optional[List]:
        """재무제표 데이터 조회"""
        url = "https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json"

        # 먼저 연결재무제표(CFS) 시도
        for fs_div in ['CFS', 'OFS']:  # CFS: 연결, OFS: 개별
            params = {
                'crtfc_key': self.api_key,
                'corp_code': corp_code,
                'bsns_year': str(year),
                'reprt_code': report_code,
                'fs_div': fs_div
            }

            for attempt in range(self.retry_count):
                try:
                    response = requests.get(url, params=params, timeout=30)
                    response.raise_for_status()

                    data = response.json()

                    if data.get('status') == '000' and 'list' in data:
                        return data['list']
                    elif data.get('status') == '013':  # 조회된 데이터 없음
                        if fs_div == 'CFS':
                            break  # 개별재무제표 시도
                        else:
                            return None

                    time.sleep(self.delay)

                except Exception as e:
                    if attempt == self.retry_count - 1:
                        print(f"  Error fetching statements: {str(e)}")
                    time.sleep(self.delay * (attempt + 1))

        return None

    def extract_revenue(self, statements: List) -> Optional[float]:
        """재무제표에서 매출액 추출"""
        if not statements:
            return None

        def clean_amount(amount_str):
            """금액 문자열을 숫자로 변환"""
            if not amount_str or amount_str == '-':
                return None
            try:
                # 쉼표 제거 및 숫자 변환
                return float(amount_str.replace(',', ''))
            except:
                return None

        for item in statements:
            account_nm = item.get('account_nm', '')
            sj_nm = item.get('sj_nm', '')
            thstrm_amount = item.get('thstrm_amount', '')

            # 손익계산서 항목만 확인
            if any(x in sj_nm for x in ['IS', '손익계산서', 'PL', 'CI', '포괄손익계산서']):
                # 매출액
                if any(x in account_nm for x in ['매출액', '수익(매출액)', '영업수익', '매출']):
                    if '합계' not in account_nm or '매출액' == account_nm:
                        current = clean_amount(thstrm_amount)
                        if current is not None:
                            return current

        return None

    def get_revenue_prev(self, corp_code: str, year: int, quarter: str) -> Optional[float]:
        """전년 동기 매출액 조회"""
        prev_year = year - 1
        report_code = REPORT_CODES[quarter]

        # 전년 동기 재무제표 조회
        statements = self.get_financial_statements(corp_code, prev_year, report_code)

        if statements:
            revenue = self.extract_revenue(statements)
            return revenue

        return None

    def process_company(self, df_company: pd.DataFrame) -> pd.DataFrame:
        """한 기업의 모든 row에 대해 revenue_prev 수집"""
        corp_code = df_company.iloc[0]['corp_code']
        company_name = df_company.iloc[0]['company_name']

        print(f"\nProcessing {company_name} ({corp_code})")

        # revenue_prev 컬럼이 없으면 추가
        if 'revenue_prev' not in df_company.columns:
            df_company['revenue_prev'] = None

        for idx, row in df_company.iterrows():
            year = row['year']
            quarter = row['quarter']

            # 이미 revenue_prev가 있으면 스킵
            if pd.notna(row.get('revenue_prev')):
                print(f"  {year} {quarter}: already exists (skipping)")
                continue

            print(f"  {year} {quarter}...", end=' ')

            try:
                # 전년 동기 매출액 수집
                revenue_prev = self.get_revenue_prev(corp_code, year, quarter)

                if revenue_prev is not None:
                    df_company.loc[idx, 'revenue_prev'] = revenue_prev
                    print(f"✓ ({revenue_prev:,.0f})")
                else:
                    df_company.loc[idx, 'revenue_prev'] = None
                    print("✗ (No data)")

                time.sleep(self.delay)

            except Exception as e:
                print(f"✗ Error: {str(e)}")
                df_company.loc[idx, 'revenue_prev'] = None

        return df_company

    def run(self):
        """메인 실행 함수"""
        # 전체 데이터 로드
        if not os.path.exists(INPUT_FILE):
            print(f"Error: {INPUT_FILE} not found")
            return

        # corp_code와 stock_code를 문자열로 읽기
        df = pd.read_csv(INPUT_FILE, dtype={'corp_code': str, 'stock_code': str})

        # revenue_prev 컬럼이 없으면 추가
        if 'revenue_prev' not in df.columns:
            df['revenue_prev'] = None

        # corp_code를 8자리 문자열로 변환
        df['corp_code'] = df['corp_code'].apply(lambda x: str(x).zfill(8) if pd.notna(x) else x)

        print(f"Total rows: {len(df)}")
        print(f"Unique companies: {df['corp_code'].nunique()}")

        # 이미 수집된 데이터 확인
        completed_rows = df[pd.notna(df['revenue_prev'])].shape[0]
        remaining_rows = df[pd.isna(df['revenue_prev'])].shape[0]
        print(f"Already completed: {completed_rows} rows")
        print(f"Remaining: {remaining_rows} rows")

        if remaining_rows == 0:
            print("All revenue_prev values have been collected!")
            return

        # corp_code별로 그룹화 (CSV 순서 유지)
        grouped = df.groupby('corp_code', sort=False)
        total_companies = df['corp_code'].nunique()

        # 아직 완료되지 않은 기업만 필터링
        companies_to_process = []
        for corp_code, df_company in grouped:
            if df_company['revenue_prev'].isna().any():
                companies_to_process.append((corp_code, df_company))

        print(f"Companies to process: {len(companies_to_process)}")

        # 각 기업별로 데이터 수집
        processed_count = 0
        for corp_code, df_company in companies_to_process:
            progress_pct = (processed_count / len(companies_to_process)) * 100
            print(f"\n[{processed_count + 1}/{len(companies_to_process)}] ({progress_pct:.1f}%)")

            try:
                # 한 기업의 모든 row에 대해 revenue_prev 수집
                df_updated = self.process_company(df_company.copy())

                # DataFrame 업데이트
                df.loc[df_updated.index, 'revenue_prev'] = df_updated['revenue_prev']

                # CSV에 즉시 저장 (전체 데이터프레임)
                df.to_csv(OUTPUT_FILE, index=False, encoding='utf-8-sig')
                print(f"  ✅ Saved to {OUTPUT_FILE}")

                processed_count += 1

            except KeyboardInterrupt:
                print("\n\nProcess interrupted by user")
                print(f"Data saved in CSV. You can resume later.")
                # 중단 시에도 저장
                df.to_csv(OUTPUT_FILE, index=False, encoding='utf-8-sig')
                break

            except Exception as e:
                print(f"  ❌ Error processing {corp_code}: {str(e)}")
                continue

        print("\n" + "="*60)
        print(f"Collection completed!")
        print(f"Total processed: {processed_count} companies")
        print(f"Output file: {OUTPUT_FILE}")

        # 최종 통계
        df_final = pd.read_csv(OUTPUT_FILE, dtype={'corp_code': str, 'stock_code': str})
        completed_rows = df_final[pd.notna(df_final['revenue_prev'])].shape[0]
        remaining_rows = df_final[pd.isna(df_final['revenue_prev'])].shape[0]
        print(f"Completed rows: {completed_rows}")
        print(f"Remaining rows: {remaining_rows}")

def main():
    """메인 실행"""
    collector = DARTRevenuePrevCollector()

    print("="*60)
    print("DART Revenue Prev Collector")
    print("="*60)
    print(f"Source: {INPUT_FILE}")
    print(f"Output: {OUTPUT_FILE}")
    print("="*60)

    print("\nStarting collection...")
    print("Press Ctrl+C to interrupt (data is saved after each company)")

    collector.run()

if __name__ == "__main__":
    main()
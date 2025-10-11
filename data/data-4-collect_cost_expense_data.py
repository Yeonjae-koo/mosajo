#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DART API를 활용한 매출원가 및 판매비와관리비 수집 스크립트
- 대상: financial_data.csv의 기업들
- 수집 항목: cost_sold (매출원가), expenses (판매비와관리비)
- 기간: 2023년 1분기 ~ 2025년 2분기
- 특징: 중단 후 재시작 가능, 기업별 즉시 저장, 기존 데이터에 추가
"""

import os
import sys
import requests
import pandas as pd
import numpy as np
from datetime import datetime
import time
from dotenv import load_dotenv
from typing import Dict, List, Optional, Tuple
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
DATA_FILE = 'financial_data.csv'
PROGRESS_FILE = 'cost_expense_progress.json'

# 보고서 코드 매핑
REPORT_CODES = {
    'Q1': '11013',  # 1분기보고서
    'Q2': '11012',  # 반기보고서
    'Q3': '11014',  # 3분기보고서
    'Q4': '11011'   # 사업보고서
}

class DARTCostExpenseCollector:
    def __init__(self):
        self.api_key = API_KEY
        self.retry_count = 3
        self.delay = 0.5  # API 호출 간격
        self.progress = self.load_progress()

    def load_progress(self) -> Dict:
        """진행 상황 로드"""
        if os.path.exists(PROGRESS_FILE):
            with open(PROGRESS_FILE, 'r') as f:
                return json.load(f)
        return {'completed_companies': []}

    def save_progress(self):
        """진행 상황 저장"""
        with open(PROGRESS_FILE, 'w') as f:
            json.dump(self.progress, f)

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

    def extract_cost_expense_values(self, statements: List) -> Dict:
        """재무제표에서 매출원가와 판매비와관리비 추출"""
        values = {
            'cost_sold': None,
            'expenses': None
        }

        if not statements:
            return values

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

            current = clean_amount(thstrm_amount)

            # 손익계산서 항목만 확인 (IS, PL, CI)
            if any(x in sj_nm for x in ['IS', '손익계산서', 'PL', 'CI', '포괄손익계산서']):
                # 매출원가 확인
                if any(x in account_nm for x in ['매출원가', '영업비용', '제조원가', '용역원가', '상품매출원가']):
                    if values['cost_sold'] is None:
                        values['cost_sold'] = current

                # 판매비와관리비 확인
                # 일부 회사는 판매비와 관리비를 따로 표시하는 경우도 있음
                if any(x in account_nm for x in ['판매비와관리비', '판매비 및 관리비', '판매비와 관리비',
                                                   '판매관리비', '판관비', '영업비용합계']):
                    # 영업비용합계인 경우 매출원가가 이미 있으면 무시
                    if '영업비용합계' in account_nm and values['cost_sold'] is not None:
                        continue
                    if values['expenses'] is None:
                        values['expenses'] = current

        return values

    def collect_company_cost_expense(self, corp_code: str, company_name: str) -> Dict[Tuple[int, str], Dict]:
        """한 기업의 모든 기간 매출원가/판매비와관리비 수집"""
        results = {}

        print(f"\nCollecting cost/expense for {company_name} ({corp_code})")

        for year in [2023, 2024, 2025]:
            quarters = ['Q1', 'Q2', 'Q3', 'Q4']
            if year == 2025:
                quarters = ['Q1', 'Q2']  # 2025년은 2분기까지만

            for quarter in quarters:
                report_code = REPORT_CODES[quarter]
                print(f"  {year} {quarter}...", end=' ')

                # 재무제표 데이터 조회
                statements = self.get_financial_statements(corp_code, year, report_code)

                if statements:
                    # 매출원가/판매비와관리비 추출
                    values = self.extract_cost_expense_values(statements)
                    results[(year, quarter)] = values
                    print(f"✓ (cost: {values['cost_sold']}, expenses: {values['expenses']})")
                else:
                    results[(year, quarter)] = {'cost_sold': None, 'expenses': None}
                    print("✗ (No data)")

                time.sleep(self.delay)

        return results

    def update_dataframe_with_cost_expense(self, df: pd.DataFrame) -> pd.DataFrame:
        """DataFrame에 매출원가/판매비와관리비 열 추가 및 업데이트"""
        # cost_sold와 expenses 열이 없으면 추가
        if 'cost_sold' not in df.columns:
            df['cost_sold'] = None
        if 'expenses' not in df.columns:
            df['expenses'] = None

        # 고유한 기업 목록 추출
        unique_companies = df[['corp_code', 'company_name']].drop_duplicates()
        total_companies = len(unique_companies)

        # 이미 완료된 기업 목록
        completed = set(self.progress.get('completed_companies', []))

        print(f"\nTotal unique companies: {total_companies}")
        print(f"Already completed: {len(completed)}")
        print(f"To be processed: {total_companies - len(completed)}")

        # 각 기업에 대해 처리
        for idx, (_, company_row) in enumerate(unique_companies.iterrows()):
            corp_code = str(company_row['corp_code']).zfill(8)
            company_name = company_row['company_name']

            # 이미 처리된 기업은 건너뛰기
            if corp_code in completed:
                continue

            # 진행률 표시
            progress_pct = ((len(completed) + 1) / total_companies) * 100
            print(f"\n[{len(completed) + 1}/{total_companies}] ({progress_pct:.1f}%)")

            try:
                # 해당 기업의 매출원가/판매비와관리비 수집
                cost_expense_data = self.collect_company_cost_expense(corp_code, company_name)

                # DataFrame 업데이트
                for (year, quarter), values in cost_expense_data.items():
                    mask = (df['corp_code'] == company_row['corp_code']) & \
                           (df['year'] == year) & \
                           (df['quarter'] == quarter)

                    if mask.any():
                        df.loc[mask, 'cost_sold'] = values['cost_sold']
                        df.loc[mask, 'expenses'] = values['expenses']

                # 완료 목록에 추가
                completed.add(corp_code)
                self.progress['completed_companies'] = list(completed)
                self.save_progress()

                # 중간 저장 (기업별로)
                df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')
                print(f"  ✅ {company_name} completed and saved")

            except KeyboardInterrupt:
                print("\n\nProcess interrupted by user")
                print(f"Progress saved. You can resume from {company_name}")
                df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')
                break

            except Exception as e:
                print(f"  ❌ Error processing {company_name}: {str(e)}")
                continue

        return df

    def run(self):
        """메인 실행 함수"""
        # 기존 financial_data.csv 로드
        if not os.path.exists(DATA_FILE):
            print(f"Error: {DATA_FILE} not found")
            return

        print(f"Loading {DATA_FILE}...")
        df = pd.read_csv(DATA_FILE, dtype={'corp_code': str, 'stock_code': str})

        # corp_code를 8자리 문자열로 정규화
        df['corp_code'] = df['corp_code'].apply(lambda x: str(x).zfill(8) if pd.notna(x) else x)

        print(f"Total records: {len(df)}")
        print(f"Unique companies: {df['corp_code'].nunique()}")

        # 매출원가/판매비와관리비 데이터 수집 및 업데이트
        df_updated = self.update_dataframe_with_cost_expense(df)

        # 최종 저장
        df_updated.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')

        print("\n" + "="*60)
        print("Collection completed!")
        print(f"Output file: {DATA_FILE}")

        # 통계 출력
        if 'cost_sold' in df_updated.columns:
            cost_sold_count = df_updated['cost_sold'].notna().sum()
            expenses_count = df_updated['expenses'].notna().sum()
            print(f"Records with cost_sold: {cost_sold_count}/{len(df_updated)} ({cost_sold_count/len(df_updated)*100:.1f}%)")
            print(f"Records with expenses: {expenses_count}/{len(df_updated)} ({expenses_count/len(df_updated)*100:.1f}%)")

def main():
    """메인 실행"""
    collector = DARTCostExpenseCollector()

    print("="*60)
    print("DART Cost & Expense Data Collector")
    print("="*60)
    print(f"Data file: {DATA_FILE}")
    print(f"Items: cost_sold (매출원가), expenses (판매비와관리비)")
    print(f"Period: 2023 Q1 ~ 2025 Q2")
    print("="*60)

    print("\nStarting collection...")
    print("Press Ctrl+C to interrupt (data is saved after each company)")

    collector.run()

    # 진행 파일 정리
    if os.path.exists(PROGRESS_FILE):
        # 모든 작업이 완료되면 진행 파일 삭제
        response = input("\nDelete progress file? (y/n): ")
        if response.lower() == 'y':
            os.remove(PROGRESS_FILE)
            print(f"{PROGRESS_FILE} deleted")

if __name__ == "__main__":
    main()
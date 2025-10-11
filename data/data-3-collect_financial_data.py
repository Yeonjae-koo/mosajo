#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DART API를 활용한 분기별 재무정보 수집 스크립트
- 대상: no-etc-naver_theme_stocks.csv의 기업들
- 기간: 2023년 1분기 ~ 2025년 2분기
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
STOCKS_FILE = 'no-etc-naver_theme_stocks.csv'
OUTPUT_FILE = 'financial_data.csv'

# 보고서 코드 매핑
REPORT_CODES = {
    'Q1': '11013',  # 1분기보고서
    'Q2': '11012',  # 반기보고서
    'Q3': '11014',  # 3분기보고서
    'Q4': '11011'   # 사업보고서
}

# 수집할 기간 정의
PERIODS = [
    (2023, 'Q1'), (2023, 'Q2'), (2023, 'Q3'), (2023, 'Q4'),
    (2024, 'Q1'), (2024, 'Q2'), (2024, 'Q3'), (2024, 'Q4'),
    (2025, 'Q1'), (2025, 'Q2')
]

class DARTFinancialCollector:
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

    def extract_financial_values(self, statements: List) -> Dict:
        """재무제표에서 필요한 값 추출"""
        values = {
            'total_assets': None,
            'total_liabilities': None,
            'total_equity': None,
            'revenue': None,
            'operating_income': None,
            'net_income': None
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

            # 재무상태표 항목 (BS)
            if 'BS' in sj_nm or '재무상태표' in sj_nm:
                if '자산총계' in account_nm:
                    values['total_assets'] = current
                elif '부채총계' in account_nm:
                    values['total_liabilities'] = current
                elif '자본총계' in account_nm:
                    values['total_equity'] = current

            # 손익계산서 항목 (IS, PL, CI)
            elif any(x in sj_nm for x in ['IS', '손익계산서', 'PL', 'CI', '포괄손익계산서']):
                # 매출액
                if any(x in account_nm for x in ['매출액', '수익(매출액)', '영업수익', '매출']):
                    if '합계' not in account_nm or '매출액' == account_nm:
                        if values['revenue'] is None:
                            values['revenue'] = current

                # 영업이익
                if '영업이익' in account_nm and '손실' not in account_nm:
                    if values['operating_income'] is None:
                        values['operating_income'] = current

                # 당기순이익
                if any(x in account_nm for x in ['당기순이익', '분기순이익', '반기순이익']):
                    if '지배' not in account_nm:  # 지배기업 소유주 귀속 제외
                        if values['net_income'] is None:
                            values['net_income'] = current

        return values


    def collect_company_data(self, corp_code: str, company_name: str, stock_code: str, category: str) -> List[Dict]:
        """한 기업의 모든 기간 재무정보 수집"""
        results = []

        print(f"\nCollecting data for {company_name} ({stock_code})")

        for year, quarter in PERIODS:
            report_code = REPORT_CODES[quarter]
            print(f"  {year} {quarter}...", end=' ')

            # 재무제표 데이터 조회
            statements = self.get_financial_statements(corp_code, year, report_code)

            if statements:
                # 재무 값 추출
                values = self.extract_financial_values(statements)

                # 결과 저장
                result = {
                    'category': category,
                    'collected_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'company_name': company_name,
                    'corp_code': corp_code,
                    'stock_code': stock_code,
                    'year': year,
                    'quarter': quarter,
                    'total_assets': values['total_assets'],
                    'total_liabilities': values['total_liabilities'],
                    'total_equity': values['total_equity'],
                    'revenue': values['revenue'],
                    'operating_income': values['operating_income'],
                    'net_income': values['net_income']
                }

                results.append(result)
                print("✓")
            else:
                # 데이터가 없는 경우에도 빈 레코드 생성
                result = {
                    'category': category,
                    'collected_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'company_name': company_name,
                    'corp_code': corp_code,
                    'stock_code': stock_code,
                    'year': year,
                    'quarter': quarter,
                    'total_assets': None,
                    'total_liabilities': None,
                    'total_equity': None,
                    'revenue': None,
                    'operating_income': None,
                    'net_income': None
                }
                results.append(result)
                print("✗ (No data)")

            time.sleep(self.delay)

        return results

    def save_to_csv(self, data: List[Dict]):
        """CSV 파일에 데이터 저장 (기존 데이터에 추가)"""
        df_new = pd.DataFrame(data)

        if os.path.exists(OUTPUT_FILE):
            # 기존 파일이 있으면 읽어서 병합 (corp_code와 stock_code를 문자열로 읽기)
            df_existing = pd.read_csv(OUTPUT_FILE, dtype={'corp_code': str, 'stock_code': str})
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        else:
            df_combined = df_new

        # CSV로 저장
        df_combined.to_csv(OUTPUT_FILE, index=False, encoding='utf-8-sig')
        print(f"  Saved {len(data)} records to {OUTPUT_FILE}")

    def run(self):
        """메인 실행 함수"""
        # 전체 기업 리스트 로드
        if not os.path.exists(STOCKS_FILE):
            print(f"Error: {STOCKS_FILE} not found")
            return

        # corp_code와 stock_code를 문자열로 읽기
        df_stocks = pd.read_csv(STOCKS_FILE, dtype={'corp_code': str, 'stock_code': str})

        # 고유 기업 추출 (corp_code 기준)
        df_unique = df_stocks.drop_duplicates(subset=['corp_code'])
        print(f"Total unique companies: {len(df_unique)}")

        # CSV 파일에서 이미 수집된 데이터 확인 (JSON 진행 파일 무시)
        completed_corps = set()
        if os.path.exists(OUTPUT_FILE):
            df_existing = pd.read_csv(OUTPUT_FILE, dtype={'corp_code': str, 'stock_code': str})
            # corp_code를 8자리 문자열로 변환
            completed_corps = set(df_existing['corp_code'].apply(lambda x: str(x).zfill(8) if pd.notna(x) else x).unique())
            print(f"Already completed (from CSV): {len(completed_corps)} companies")

        # 수집할 기업 필터링
        df_to_collect = df_unique[~df_unique['corp_code'].isin(completed_corps)]
        print(f"Companies to collect: {len(df_to_collect)}")

        if len(df_to_collect) == 0:
            print("All companies have been collected!")
            return

        # 진행상황 출력
        total_companies = len(df_unique)

        # 각 기업별로 데이터 수집
        for idx, row in df_to_collect.iterrows():
            # corp_code를 8자리 문자열로 변환 (앞에 0 패딩)
            corp_code = str(row['corp_code']).zfill(8)
            company_name = row['stock_name']
            stock_code = str(row['stock_code'])  # stock_code도 문자열로 처리
            category = row.get('category', '')

            # 진행률 표시
            completed_count = len(completed_corps)
            progress_pct = (completed_count / total_companies) * 100
            print(f"\n[{completed_count + 1}/{total_companies}] ({progress_pct:.1f}%)")

            try:
                # 한 기업의 모든 기간 데이터 수집
                company_data = self.collect_company_data(
                    corp_code, company_name, stock_code, category
                )

                if company_data:
                    # CSV에 즉시 저장
                    self.save_to_csv(company_data)

                    # 완료 목록에 추가
                    completed_corps.add(corp_code)

                    print(f"  ✅ {company_name} completed")

            except KeyboardInterrupt:
                print("\n\nProcess interrupted by user")
                print(f"Data saved in CSV. You can resume from {company_name}")
                break

            except Exception as e:
                print(f"  ❌ Error processing {company_name}: {str(e)}")
                continue

        print("\n" + "="*60)
        print(f"Collection completed!")
        print(f"Total processed: {len(completed_corps)} companies")
        print(f"Output file: {OUTPUT_FILE}")

        # 최종 통계
        if os.path.exists(OUTPUT_FILE):
            df_final = pd.read_csv(OUTPUT_FILE)
            print(f"Total records in CSV: {len(df_final)}")
            print(f"Unique companies in CSV: {df_final['corp_code'].nunique()}")

def main():
    """메인 실행"""
    collector = DARTFinancialCollector()

    print("="*60)
    print("DART Financial Data Collector")
    print("="*60)
    print(f"Period: 2023 Q1 ~ 2025 Q2")
    print(f"Source: {STOCKS_FILE}")
    print(f"Output: {OUTPUT_FILE}")
    print("="*60)

    print("\nStarting collection...")
    print("Press Ctrl+C to interrupt (data is saved after each company)")

    collector.run()

if __name__ == "__main__":
    main()
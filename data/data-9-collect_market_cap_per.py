#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
KRX API를 활용한 시가총액 및 PER 수집 스크립트
- 대상: financial_data.csv의 기업들
- 수집 항목: market_capitalization (시가총액), per (주가수익비율)
- 기간: 2023년 1분기 ~ 2025년 2분기
- 기준일: 1Q: 5/15, 2Q: 8/14, 3Q: 11/15, 4Q: 3/31
- 특징: 중단 후 재시작 가능, 기업별 즉시 저장, 기존 데이터에 추가
"""

import os
import sys
import pandas as pd
import numpy as np
from pykrx import stock
from datetime import datetime, timedelta
import time
from typing import Dict, List, Optional, Tuple
import json

# 파일 경로
DATA_FILE = 'financial_data.csv'
PROGRESS_FILE = 'market_cap_per_progress.json'

# 분기별 기준일 매핑
QUARTER_DATES = {
    'Q1': (5, 15),   # 5월 15일
    'Q2': (8, 14),   # 8월 14일
    'Q3': (11, 15),  # 11월 15일
    'Q4': (3, 31)    # 3월 31일 (다음 해)
}


class KRXMarketDataCollector:
    def __init__(self):
        self.retry_count = 3
        self.delay = 0.3  # API 호출 간격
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

    def get_quarter_date(self, year: int, quarter: str) -> str:
        """분기 기준일 계산"""
        month, day = QUARTER_DATES[quarter]

        # Q4의 경우 다음 해 3월 31일
        if quarter == 'Q4':
            date_year = year + 1
        else:
            date_year = year

        # 해당 날짜가 주말인 경우 이전 영업일로 조정
        target_date = datetime(date_year, month, day)

        # 주말이면 금요일로 조정
        if target_date.weekday() == 5:  # 토요일
            target_date -= timedelta(days=1)
        elif target_date.weekday() == 6:  # 일요일
            target_date -= timedelta(days=2)

        return target_date.strftime('%Y%m%d')

    def get_market_data(self, stock_code: str, target_date: str) -> Tuple[Optional[float], Optional[float]]:
        """특정 날짜의 시가총액과 PER 조회"""
        if not stock_code or pd.isna(stock_code):
            return None, None

        # 종목코드를 6자리 문자열로 변환
        stock_code = str(stock_code).zfill(6)

        market_cap = None
        per = None

        for attempt in range(self.retry_count):
            try:
                # 시가총액 조회 (단위: 원)
                # get_market_cap_by_date 사용: fromdate, todate, ticker
                cap_df = stock.get_market_cap_by_date(target_date, target_date, stock_code)

                if not cap_df.empty and '시가총액' in cap_df.columns:
                    # 시가총액은 원 단위로 반환됨
                    market_cap = float(cap_df['시가총액'].iloc[0])

                time.sleep(self.delay)

                # PER 조회
                # get_market_fundamental_by_date 사용: fromdate, todate, ticker
                fundamental_df = stock.get_market_fundamental_by_date(target_date, target_date, stock_code)

                if not fundamental_df.empty and 'PER' in fundamental_df.columns:
                    per_value = fundamental_df['PER'].iloc[0]
                    # 0이나 음수가 아닌 경우만 저장
                    if per_value > 0:
                        per = float(per_value)

                return market_cap, per

            except Exception as e:
                if attempt == self.retry_count - 1:
                    print(f"\n    ⚠️  Error: {str(e)}")
                time.sleep(self.delay * (attempt + 1))

        return market_cap, per

    def collect_company_market_data(self, stock_code: str, company_name: str) -> Dict[Tuple[int, str], Dict]:
        """한 기업의 모든 분기 시가총액/PER 수집"""
        results = {}

        print(f"\nCollecting market data for {company_name} ({stock_code})")

        for year in [2023, 2024, 2025]:
            quarters = ['Q1', 'Q2', 'Q3', 'Q4']
            if year == 2025:
                quarters = ['Q1', 'Q2']  # 2025년은 2분기까지만

            for quarter in quarters:
                target_date = self.get_quarter_date(year, quarter)
                print(f"  {year} {quarter} ({target_date})...", end=' ')

                # 시가총액과 PER 조회
                market_cap, per = self.get_market_data(stock_code, target_date)

                results[(year, quarter)] = {
                    'market_capitalization': market_cap,
                    'per': per
                }

                if market_cap is not None or per is not None:
                    cap_str = f"{market_cap:,.0f}" if market_cap else "N/A"
                    per_str = f"{per:.2f}" if per else "N/A"
                    print(f"✓ (cap: {cap_str}, per: {per_str})")
                else:
                    print("✗ (No data)")

                time.sleep(self.delay)

        return results

    def update_dataframe_with_market_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """DataFrame에 시가총액/PER 열 추가 및 업데이트"""
        # market_capitalization과 per 열이 없으면 추가
        if 'market_capitalization' not in df.columns:
            df['market_capitalization'] = None
        if 'per' not in df.columns:
            df['per'] = None

        # 고유한 기업 목록 추출 (stock_code가 있는 기업만)
        unique_companies = df[df['stock_code'].notna()][['stock_code', 'company_name']].drop_duplicates()
        total_companies = len(unique_companies)

        # 이미 완료된 기업 목록
        completed = set(self.progress.get('completed_companies', []))

        print(f"\nTotal unique companies with stock code: {total_companies}")
        print(f"Already completed: {len(completed)}")
        print(f"To be processed: {total_companies - len(completed)}")

        # 각 기업에 대해 처리
        for idx, (_, company_row) in enumerate(unique_companies.iterrows()):
            stock_code = str(company_row['stock_code']).zfill(6)
            company_name = company_row['company_name']

            # 이미 처리된 기업은 건너뛰기
            if stock_code in completed:
                continue

            # 진행률 표시
            progress_pct = ((len(completed) + 1) / total_companies) * 100
            print(f"\n[{len(completed) + 1}/{total_companies}] ({progress_pct:.1f}%)")

            try:
                # 해당 기업의 시가총액/PER 수집
                market_data = self.collect_company_market_data(stock_code, company_name)

                # DataFrame 업데이트
                for (year, quarter), values in market_data.items():
                    mask = (df['stock_code'] == company_row['stock_code']) & \
                           (df['year'] == year) & \
                           (df['quarter'] == quarter)

                    if mask.any():
                        df.loc[mask, 'market_capitalization'] = values['market_capitalization']
                        df.loc[mask, 'per'] = values['per']

                # 완료 목록에 추가
                completed.add(stock_code)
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
        df = pd.read_csv(DATA_FILE, dtype={'stock_code': str})

        # stock_code를 6자리 문자열로 정규화
        df['stock_code'] = df['stock_code'].apply(lambda x: str(x).zfill(6) if pd.notna(x) else x)

        print(f"Total records: {len(df)}")
        print(f"Unique companies: {df['stock_code'].nunique()}")

        # 시가총액/PER 데이터 수집 및 업데이트
        df_updated = self.update_dataframe_with_market_data(df)

        # 최종 저장
        df_updated.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')

        print("\n" + "="*60)
        print("Collection completed!")
        print(f"Output file: {DATA_FILE}")

        # 통계 출력
        if 'market_capitalization' in df_updated.columns:
            cap_count = df_updated['market_capitalization'].notna().sum()
            per_count = df_updated['per'].notna().sum()
            print(f"Records with market_capitalization: {cap_count}/{len(df_updated)} ({cap_count/len(df_updated)*100:.1f}%)")
            print(f"Records with PER: {per_count}/{len(df_updated)} ({per_count/len(df_updated)*100:.1f}%)")


def main():
    """메인 실행"""
    collector = KRXMarketDataCollector()

    print("="*60)
    print("KRX Market Data Collector")
    print("="*60)
    print(f"Data file: {DATA_FILE}")
    print(f"Items: market_capitalization (시가총액), per (주가수익비율)")
    print(f"Period: 2023 Q1 ~ 2025 Q2")
    print(f"Quarter dates: Q1=5/15, Q2=8/14, Q3=11/15, Q4=3/31(next year)")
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
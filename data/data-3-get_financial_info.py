#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import requests
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
import time
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# .env.local 파일에서 환경 변수 로드
load_dotenv('.env.local')

# API 키 가져오기
API_KEY = os.getenv('DART_API_KEY')

if not API_KEY:
    logging.error("Error: DART_API_KEY not found in .env.local")
    sys.exit(1)

# 보고서 코드 매핑
REPORT_CODES = {
    '1분기': '11013',
    '반기': '11012',
    '3분기': '11014',
    '사업': '11011'
}

# 지표 분류 코드
IDX_CODES = {
    '수익성지표': 'M210000',
    '안정성지표': 'M220000',
    '성장성지표': 'M230000',
    '활동성지표': 'M240000'
}

def get_financial_metrics(corp_code, year, report_code):
    """단일회사 주요 재무지표 조회"""
    url = "https://opendart.fss.or.kr/api/fnlttSinglIndx.json"

    all_metrics = []

    # 모든 지표 분류에 대해 데이터 조회
    for idx_name, idx_code in IDX_CODES.items():
        params = {
            'crtfc_key': API_KEY,
            'corp_code': corp_code,
            'bsns_year': str(year),
            'reprt_code': report_code,
            'idx_cl_code': idx_code
        }

        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()

            if data['status'] == '000' and 'list' in data:
                for item in data['list']:
                    all_metrics.append({
                        'idx_cl_nm': item.get('idx_cl_nm'),
                        'idx_nm': item.get('idx_nm'),
                        'idx_val': item.get('idx_val'),
                        'stlm_dt': item.get('stlm_dt')
                    })

            # API 호출 제한 방지를 위한 딜레이
            time.sleep(0.5)

        except Exception as e:
            logging.debug(f"Error fetching {idx_name} for {year} {report_code}: {str(e)}")

    return all_metrics

def get_financial_statements(corp_code, year, report_code):
    """재무제표 데이터 조회 (단일회사 전체 재무제표)"""
    url = "https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json"

    params = {
        'crtfc_key': API_KEY,
        'corp_code': corp_code,
        'bsns_year': str(year),
        'reprt_code': report_code,
        'fs_div': 'CFS'  # 연결재무제표
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()

        data = response.json()

        if data['status'] == '000' and 'list' in data:
            return data['list']
        else:
            # 연결재무제표가 없으면 개별재무제표 시도
            params['fs_div'] = 'OFS'
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()
            if data['status'] == '000' and 'list' in data:
                return data['list']

    except Exception as e:
        logging.debug(f"Error fetching financial statements for {year} {report_code}: {str(e)}")

    return []

def extract_financial_values(statements):
    """재무제표에서 필요한 값 추출"""
    result = {
        'total_assets': None,
        'total_liabilities': None,
        'total_equity': None,
        'revenue': None,
        'revenue_prev': None,
        'operating_income': None,
        'operating_income_prev': None,
        'net_income': None,
        'net_income_prev': None
    }

    for item in statements:
        account_nm = item.get('account_nm', '')
        thstrm_amount = item.get('thstrm_amount', '')
        frmtrm_amount = item.get('frmtrm_amount', '')

        # 금액 문자열을 숫자로 변환
        def clean_amount(amount_str):
            if not amount_str or amount_str == '-':
                return None
            try:
                # 쉼표 제거 및 숫자 변환
                return float(amount_str.replace(',', ''))
            except:
                return None

        current = clean_amount(thstrm_amount)
        previous = clean_amount(frmtrm_amount)

        # 자산총계
        if '자산총계' in account_nm:
            result['total_assets'] = current

        # 부채총계
        if '부채총계' in account_nm:
            result['total_liabilities'] = current

        # 자본총계
        if '자본총계' in account_nm:
            result['total_equity'] = current

        # 매출액/수익
        if '매출액' in account_nm or '수익(매출액)' in account_nm:
            result['revenue'] = current
            result['revenue_prev'] = previous

        # 영업이익
        if '영업이익' in account_nm and '손실' not in account_nm:
            result['operating_income'] = current
            result['operating_income_prev'] = previous

        # 당기순이익
        if '당기순이익' in account_nm:
            result['net_income'] = current
            result['net_income_prev'] = previous

    return result

def calculate_ratios(values):
    """재무 비율 계산"""
    ratios = {
        'revenue_growth': None,
        'operating_margin': None,
        'roe': None,
        'debt_ratio': None
    }

    # 매출성장률
    if values['revenue'] and values['revenue_prev'] and values['revenue_prev'] != 0:
        ratios['revenue_growth'] = (values['revenue'] - values['revenue_prev']) / abs(values['revenue_prev'])

    # 영업이익률
    if values['operating_income'] and values['revenue'] and values['revenue'] != 0:
        ratios['operating_margin'] = values['operating_income'] / values['revenue']

    # ROE
    if values['net_income'] and values['total_equity'] and values['total_equity'] != 0:
        ratios['roe'] = values['net_income'] / values['total_equity']

    # 부채비율
    if values['total_liabilities'] and values['total_equity'] and values['total_equity'] != 0:
        ratios['debt_ratio'] = values['total_liabilities'] / values['total_equity']

    return ratios

def get_quarter_from_report_code(report_code):
    """보고서 코드에서 분기 정보 추출"""
    mapping = {
        '11013': 'Q1',
        '11012': 'Q2',
        '11014': 'Q3',
        '11011': 'Q4'
    }
    return mapping.get(report_code, '')

def main():
    """메인 실행 함수"""

    # theme_companies.csv 파일 읽기
    theme_companies_df = pd.read_csv('./theme_companies.csv', encoding='utf-8-sig')

    # listed_CORPCODE.csv 파일 읽기
    listed_corp_df = pd.read_csv('./data/listed_CORPCODE.csv')

    # 결과를 저장할 리스트
    all_results = []

    # 각 기업에 대해 처리
    for idx, row in theme_companies_df.iterrows():
        company_name = row['기업명']
        theme_name = row['테마명(영어)']

        # listed_CORPCODE에서 해당 기업 찾기
        corp_info = listed_corp_df[listed_corp_df['corp_name'] == company_name]

        if corp_info.empty:
            logging.info(f"Skipping {company_name}: Not found in listed_CORPCODE.csv")
            continue

        corp_code = corp_info.iloc[0]['corp_code']
        stock_code = corp_info.iloc[0]['stock_code']

        logging.info(f"Processing {company_name} (Corp Code: {corp_code}, Stock Code: {stock_code})")

        # 2023년부터 2025년까지 데이터 수집
        periods = [
            (2023, '11013'),  # 2023년 1분기
            (2023, '11012'),  # 2023년 반기
            (2023, '11014'),  # 2023년 3분기
            (2023, '11011'),  # 2023년 사업보고서
            (2024, '11013'),  # 2024년 1분기
            (2024, '11012'),  # 2024년 반기
            (2024, '11014'),  # 2024년 3분기
            (2024, '11011'),  # 2024년 사업보고서
            (2025, '11013'),  # 2025년 1분기
            (2025, '11012'),  # 2025년 반기
        ]

        for year, report_code in periods:
            logging.debug(f"  Fetching data for {year} - Report Code: {report_code}")

            # 재무제표 데이터 조회
            statements = get_financial_statements(corp_code, year, report_code)

            if statements:
                # 재무 값 추출
                values = extract_financial_values(statements)

                # 비율 계산
                ratios = calculate_ratios(values)

                # 결과 저장
                result = {
                    'company_name': company_name,
                    'corp_code': corp_code,
                    'stock_code': stock_code,
                    'theme': theme_name,
                    'year': year,
                    'quarter': get_quarter_from_report_code(report_code),
                    'collected_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'total_assets': values['total_assets'],
                    'total_liabilities': values['total_liabilities'],
                    'total_equity': values['total_equity'],
                    'revenue': values['revenue'],
                    'revenue_prev': values['revenue_prev'],
                    'operating_income': values['operating_income'],
                    'operating_income_prev': values['operating_income_prev'],
                    'net_income': values['net_income'],
                    'net_income_prev': values['net_income_prev'],
                    'revenue_growth': ratios['revenue_growth'],
                    'operating_margin': ratios['operating_margin'],
                    'roe': ratios['roe'],
                    'debt_ratio': ratios['debt_ratio']
                }

                all_results.append(result)
                logging.debug(f"    - Data collected successfully")
            else:
                logging.debug(f"    - No data available")

            # API 호출 제한 방지
            time.sleep(0.5)

    # DataFrame으로 변환
    if all_results:
        df = pd.DataFrame(all_results)

        # CSV 파일로 저장
        output_file = './data/financial-data-listed.csv'
        df.to_csv(output_file, index=False, encoding='utf-8-sig')

        logging.info(f"\nData saved to {output_file}")
        logging.info(f"Total records: {len(all_results)}")

        # 결과 요약 출력
        companies_processed = df['company_name'].nunique()
        logging.info(f"Total companies processed: {companies_processed}")

        # 테마별 기업 수
        theme_counts = df.groupby('theme')['company_name'].nunique()
        logging.info("\nCompanies by theme:")
        for theme, count in theme_counts.items():
            logging.info(f"  {theme}: {count} companies")
    else:
        logging.warning("No data collected")

if __name__ == "__main__":
    main()

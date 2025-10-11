#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DART API를 활용한 기업 사업내용 수집 스크립트
- 대상: ./data/news/before/ 폴더의 CSV 파일들에 해당하는 기업들
- 수집 내용: 사업보고서의 "사업의 내용" 섹션
- 특징: 중단 후 재시작 가능, 기업별 즉시 저장
"""

import os
import sys
import requests
import pandas as pd
import time
from datetime import datetime
from dotenv import load_dotenv
from bs4 import BeautifulSoup
import zipfile
import io
import re
from typing import Dict, List, Optional

# 환경변수 로드
load_dotenv('.env.local')

# API 키 가져오기
API_KEY = os.getenv('DART_API_KEY')

if not API_KEY:
    print("Error: DART_API_KEY not found in .env.local")
    print("Please add DART_API_KEY=your_api_key in .env.local file")
    sys.exit(1)

# 파일 경로
NEWS_DIR = './data/news/before'
CORPCODE_FILE = './data/listed-CORPCODE.csv'
OUTPUT_DIR = './data/news/introduce'
OUTPUT_FILE = os.path.join(OUTPUT_DIR, 'company_introductions.csv')

# 출력 디렉토리 생성
os.makedirs(OUTPUT_DIR, exist_ok=True)


class DARTBusinessCollector:
    def __init__(self):
        self.api_key = API_KEY
        self.retry_count = 3
        self.delay = 1.0  # API 호출 간격 (초)

    def get_company_names_from_csvs(self) -> List[str]:
        """./data/news/before/ 폴더의 CSV 파일명에서 기업명 추출"""
        company_names = []

        if not os.path.exists(NEWS_DIR):
            print(f"Error: {NEWS_DIR} directory not found")
            return []

        for filename in os.listdir(NEWS_DIR):
            if filename.startswith('news_sentiment_analysis-') and filename.endswith('.csv'):
                # 파일명에서 기업명 추출: news_sentiment_analysis-{기업명}.csv
                company_name = filename.replace('news_sentiment_analysis-', '').replace('.csv', '')
                company_names.append(company_name)

        return sorted(company_names)

    def load_corpcode_mapping(self) -> Dict[str, str]:
        """listed-CORPCODE.csv에서 기업명 -> corp_code 매핑 로드"""
        if not os.path.exists(CORPCODE_FILE):
            print(f"Error: {CORPCODE_FILE} not found")
            return {}

        # corp_code를 문자열로 읽기 (앞자리 0 보존)
        df = pd.read_csv(CORPCODE_FILE, dtype={'corp_code': str, 'stock_code': str})

        # 기업명 -> corp_code 매핑 생성
        mapping = {}
        for _, row in df.iterrows():
            corp_name = row['corp_name']
            corp_code = row['corp_code']
            mapping[corp_name] = corp_code

        return mapping

    def search_latest_annual_report(self, corp_code: str, company_name: str) -> Optional[str]:
        """최신 사업보고서의 접수번호(rcept_no) 조회"""
        url = "https://opendart.fss.or.kr/api/list.json"

        # 최근 3년간 사업보고서 검색
        current_year = datetime.now().year

        for year in range(current_year, current_year - 4, -1):
            params = {
                'crtfc_key': self.api_key,
                'corp_code': corp_code,
                'bgn_de': f'{year}0101',
                'end_de': f'{year}1231',
                'pblntf_ty': 'A',  # 정기공시
                'page_count': 100
            }

            for attempt in range(self.retry_count):
                try:
                    response = requests.get(url, params=params, timeout=30)
                    response.raise_for_status()

                    data = response.json()

                    if data.get('status') == '000' and 'list' in data:
                        # 사업보고서(report_nm에 '사업보고서' 포함) 찾기
                        for item in data['list']:
                            report_nm = item.get('report_nm', '')
                            # 정정 사업보고서가 있으면 우선, 없으면 일반 사업보고서
                            if '사업보고서' in report_nm:
                                rcept_no = item.get('rcept_no')
                                print(f"  Found report: {report_nm} ({year})")
                                return rcept_no

                    time.sleep(self.delay)
                    break  # 성공하면 retry 루프 종료

                except Exception as e:
                    if attempt == self.retry_count - 1:
                        print(f"  Error searching report: {str(e)}")
                    time.sleep(self.delay * (attempt + 1))

        return None

    def download_and_extract_business_content(self, rcept_no: str, company_name: str) -> Optional[str]:
        """사업보고서 문서 다운로드 및 '사업의 내용' 추출"""
        url = "https://opendart.fss.or.kr/api/document.xml"

        params = {
            'crtfc_key': self.api_key,
            'rcept_no': rcept_no
        }

        for attempt in range(self.retry_count):
            try:
                response = requests.get(url, params=params, timeout=60)
                response.raise_for_status()

                # ZIP 파일로 다운로드됨
                with zipfile.ZipFile(io.BytesIO(response.content)) as zip_file:
                    # ZIP 내의 모든 XML 파일 탐색
                    for file_name in zip_file.namelist():
                        if file_name.endswith('.xml'):
                            with zip_file.open(file_name) as xml_file:
                                content = xml_file.read()

                                # BeautifulSoup으로 파싱
                                soup = BeautifulSoup(content, 'lxml-xml')

                                # '사업의 내용' 섹션 찾기
                                business_content = self.extract_business_section(soup, company_name)

                                if business_content:
                                    return business_content

                print(f"  Warning: '사업의 내용' section not found in document")
                return None

            except zipfile.BadZipFile:
                print(f"  Error: Invalid ZIP file received")
                return None
            except Exception as e:
                if attempt == self.retry_count - 1:
                    print(f"  Error downloading document: {str(e)}")
                time.sleep(self.delay * (attempt + 1))

        return None

    def extract_business_section(self, soup: BeautifulSoup, company_name: str) -> Optional[str]:
        """BeautifulSoup 객체에서 '사업의 내용' 섹션 추출 - 다층 전략"""

        # Strategy 1: XML SECTION 태그 구조 기반 (가장 정확)
        content = self.find_section_by_xml_structure(soup)
        if content and self.validate_business_content(content):
            print(f"  [Strategy 1: XML Structure] Extracted {len(content)} chars")
            return content

        # Strategy 2: TITLE 태그 + 로마숫자 경계 인식
        content = self.find_section_by_title_tags(soup)
        if content and self.validate_business_content(content):
            print(f"  [Strategy 2: TITLE Tags] Extracted {len(content)} chars")
            return content

        # Strategy 3: 텍스트 기반 + 정규식 패턴
        content = self.find_section_by_text_pattern(soup)
        if content and self.validate_business_content(content, min_length=500):
            print(f"  [Strategy 3: Text Pattern] Extracted {len(content)} chars")
            return content

        # Strategy 4: Fallback - 느슨한 검증
        content = self.find_section_by_text_pattern(soup)
        if content and len(content) > 200:
            print(f"  [Strategy 4: Fallback] Extracted {len(content)} chars (low confidence)")
            return content

        return None

    def find_section_by_xml_structure(self, soup: BeautifulSoup) -> Optional[str]:
        """XML SECTION 태그 구조를 활용한 섹션 추출"""
        # DART 문서는 주로 SECTION-1, SECTION-2, SECTION-3 등의 태그 사용

        # 모든 SECTION 태그 찾기
        for section_num in ['SECTION-1', 'SECTION-2', 'section-1', 'section-2']:
            sections = soup.find_all(section_num)

            for section in sections:
                # TITLE 태그 찾기
                title_tag = section.find(['TITLE', 'title'])
                if not title_tag:
                    continue

                title_text = title_tag.get_text().strip()

                # 목차 섹션은 건너뛰기
                if self.is_table_of_contents(title_text):
                    continue

                # "II. 사업의 내용" 또는 유사한 패턴 찾기
                if re.search(r'(II|2)\.\s*사업의\s*내용', title_text):
                    # 섹션 전체 텍스트 추출
                    content = section.get_text()
                    content = self.clean_text(content)

                    # 제목 부분 제거
                    if title_text in content:
                        content = content.replace(title_text, '', 1)

                    return content.strip()

        return None

    def find_section_by_title_tags(self, soup: BeautifulSoup) -> Optional[str]:
        """TITLE 태그를 활용하여 섹션 경계 인식"""
        all_titles = soup.find_all(['TITLE', 'title'])

        start_idx = None
        end_idx = None

        for i, title_tag in enumerate(all_titles):
            title_text = title_tag.get_text().strip()

            # 목차는 건너뛰기
            if self.is_table_of_contents(title_text):
                continue

            # "II. 사업의 내용" 찾기
            if re.search(r'(II|2)\.\s*사업의\s*내용', title_text):
                start_idx = i

                # 다음 대제목(III, 3 등) 찾기
                for j in range(i + 1, len(all_titles)):
                    next_title = all_titles[j].get_text().strip()

                    # "III. 재무에 관한 사항" 또는 다음 로마숫자 대제목
                    if re.search(r'^(III|IV|V|3|4|5)\.\s*', next_title):
                        end_idx = j
                        break

                break

        if start_idx is None:
            return None

        # 시작 태그의 부모 섹션부터 종료 태그 전까지 텍스트 추출
        start_tag = all_titles[start_idx]

        if end_idx is not None:
            end_tag = all_titles[end_idx]

            # 시작과 종료 사이의 모든 텍스트 수집
            content_parts = []

            # 시작 태그의 다음 형제들부터 수집
            current = start_tag.parent
            if current:
                # 같은 레벨의 섹션 찾기
                for sibling in current.find_next_siblings():
                    # 종료 태그가 포함된 요소면 중단
                    if end_tag in sibling.find_all(['TITLE', 'title']):
                        break
                    content_parts.append(sibling.get_text())

                # 부모 내부의 텍스트도 포함
                if not content_parts:
                    content_parts.append(current.get_text())
        else:
            # 종료점이 없으면 시작 태그의 부모 전체
            current = start_tag.parent
            if current:
                content_parts = [current.get_text()]
            else:
                return None

        content = ' '.join(content_parts)
        content = self.clean_text(content)

        # 제목 부분 제거
        title_text = start_tag.get_text().strip()
        if title_text in content:
            content = content.replace(title_text, '', 1)

        return content.strip()

    def find_section_by_text_pattern(self, soup: BeautifulSoup) -> Optional[str]:
        """텍스트 패턴 매칭을 통한 섹션 추출"""
        text_content = soup.get_text()

        # 로마숫자 II 또는 아라비아 숫자 2로 시작하는 "사업의 내용" 패턴
        patterns = [
            r'II\.\s*사업의\s*내용',
            r'2\.\s*사업의\s*내용',
            r'Ⅱ\.\s*사업의\s*내용',  # 유니코드 로마숫자
        ]

        start_idx = None
        start_pattern = None

        for pattern in patterns:
            match = re.search(pattern, text_content)
            if match:
                start_idx = match.start()
                start_pattern = match.group()
                break

        if start_idx is None:
            return None

        # 종료 패턴: 다음 대제목 (III, IV, V 또는 3, 4, 5)
        end_patterns = [
            r'III\.\s*재무에\s*관한\s*사항',
            r'3\.\s*재무에\s*관한\s*사항',
            r'Ⅲ\.\s*재무',
            r'III\.\s*',  # 일반적인 III 섹션
            r'Ⅲ\.\s*',
            r'\n\s*3\.\s*[가-힣]',  # 줄바꿈 후 "3. "로 시작하는 대제목
        ]

        end_idx = len(text_content)

        for end_pattern in end_patterns:
            match = re.search(end_pattern, text_content[start_idx + 10:])
            if match:
                end_idx = start_idx + 10 + match.start()
                break

        # 추출 및 정제
        content = text_content[start_idx:end_idx]
        content = self.clean_text(content)

        # 제목 부분 제거
        if start_pattern and start_pattern in content:
            content = content.replace(start_pattern, '', 1)

        return content.strip()

    def is_table_of_contents(self, text: str) -> bool:
        """목차 섹션인지 판별"""
        toc_keywords = ['목차', '목 차', 'Table of Contents', 'Contents', 'INDEX']
        text_cleaned = text.strip()

        for keyword in toc_keywords:
            if keyword in text_cleaned:
                return True

        return False

    def validate_business_content(self, content: str, min_length: int = 1000) -> bool:
        """추출된 내용이 실제 사업 내용인지 검증"""
        if not content or len(content) < min_length:
            return False

        # 표준 소제목 키워드 체크
        standard_keywords = [
            '업계', '현황', '경쟁', '시장', '제품', '서비스',
            '영업', '매출', '사업부문', '주요', '가.', '나.'
        ]

        keyword_count = sum(1 for keyword in standard_keywords if keyword in content)

        # 최소 3개 이상의 표준 키워드 포함
        return keyword_count >= 3

    def clean_text(self, text: str) -> str:
        """텍스트 정제"""
        # 연속된 공백/줄바꿈을 하나로
        text = re.sub(r'\s+', ' ', text)
        # 앞뒤 공백 제거
        text = text.strip()
        # 특수 문자 정리
        text = text.replace('\u3000', ' ')  # 전각 공백
        text = text.replace('\xa0', ' ')    # Non-breaking space

        return text

    def load_existing_data(self) -> set:
        """기존 CSV에서 이미 처리된 기업 목록 로드"""
        if os.path.exists(OUTPUT_FILE):
            df = pd.read_csv(OUTPUT_FILE)
            return set(df['company_name'].tolist())
        return set()

    def save_to_csv(self, company_name: str, business_content: str):
        """CSV 파일에 데이터 저장 (기존 데이터에 추가)"""
        new_data = pd.DataFrame([{
            'company_name': company_name,
            'company_introduce': business_content
        }])

        if os.path.exists(OUTPUT_FILE):
            df_existing = pd.read_csv(OUTPUT_FILE)
            df_combined = pd.concat([df_existing, new_data], ignore_index=True)
        else:
            df_combined = new_data

        # CSV로 저장 (UTF-8 with BOM)
        df_combined.to_csv(OUTPUT_FILE, index=False, encoding='utf-8-sig')

    def run(self):
        """메인 실행 함수"""
        print("="*70)
        print("DART Business Content Collector")
        print("="*70)

        # 1. CSV 파일에서 기업명 추출
        print("\n[1/5] Extracting company names from CSV files...")
        company_names = self.get_company_names_from_csvs()
        print(f"  Found {len(company_names)} companies")

        if not company_names:
            print("No companies found. Exiting.")
            return

        # 2. corp_code 매핑 로드
        print("\n[2/5] Loading corp_code mapping...")
        corpcode_mapping = self.load_corpcode_mapping()
        print(f"  Loaded {len(corpcode_mapping)} corp_code mappings")

        # 3. 이미 처리된 기업 확인
        print("\n[3/5] Checking existing data...")
        completed_companies = self.load_existing_data()
        print(f"  Already processed: {len(completed_companies)} companies")

        # 4. 미처리 기업 필터링
        remaining_companies = [c for c in company_names if c not in completed_companies]
        print(f"  Remaining: {len(remaining_companies)} companies")

        if not remaining_companies:
            print("\nAll companies already processed!")
            return

        # 5. 각 기업별 데이터 수집
        print("\n[4/5] Collecting business content...")
        print("-"*70)

        success_count = 0
        fail_count = 0

        for idx, company_name in enumerate(remaining_companies, 1):
            print(f"\n[{idx}/{len(remaining_companies)}] Processing: {company_name}")

            # corp_code 찾기
            corp_code = corpcode_mapping.get(company_name)
            if not corp_code:
                print(f"  ✗ Corp code not found - skipping")
                fail_count += 1
                continue

            print(f"  Corp code: {corp_code}")

            # 최신 사업보고서 검색
            rcept_no = self.search_latest_annual_report(corp_code, company_name)
            if not rcept_no:
                print(f"  ✗ No annual report found - skipping")
                fail_count += 1
                continue

            print(f"  Receipt no: {rcept_no}")

            # 문서 다운로드 및 사업내용 추출
            business_content = self.download_and_extract_business_content(rcept_no, company_name)
            if not business_content:
                print(f"  ✗ Failed to extract business content - skipping")
                fail_count += 1
                continue

            # 추출된 내용 길이 출력
            print(f"  ✓ Extracted {len(business_content)} characters")

            # CSV에 즉시 저장
            self.save_to_csv(company_name, business_content)
            print(f"  ✓ Saved to {OUTPUT_FILE}")

            success_count += 1

            # API 호출 제한 방지를 위한 대기
            time.sleep(self.delay)

        # 6. 완료 보고
        print("\n" + "="*70)
        print("[5/5] Collection completed!")
        print(f"  Success: {success_count}")
        print(f"  Failed: {fail_count}")
        print(f"  Output file: {OUTPUT_FILE}")
        print("="*70)


if __name__ == "__main__":
    collector = DARTBusinessCollector()
    collector.run()

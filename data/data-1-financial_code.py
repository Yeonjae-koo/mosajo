# -*- coding: utf-8 -*-
import os
import requests
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
from dotenv import load_dotenv
from io import BytesIO
import json

# .env.local 파일에서 환경 변수 로드
load_dotenv('.env.local')

class DARTCorpCode:
    """DART API를 사용하여 기업 고유번호를 조회하는 클래스"""

    def __init__(self):
        self.api_key = os.getenv('DART_API_KEY')
        if not self.api_key:
            raise ValueError("DART_API_KEY가 .env.local에 설정되지 않았습니다")

        self.base_url = "https://opendart.fss.or.kr/api/corpCode.xml"
        self.corp_codes = []

    def download_corp_codes(self, save_zip=True, zip_filename='corp_codes.zip'):
        """DART API에서 전체 기업 고유번호 ZIP 파일을 다운로드"""
        print("기업 고유번호 데이터를 다운로드 중...")

        params = {
            'crtfc_key': self.api_key
        }

        try:
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()

            # ZIP 파일을 로컬에 저장 (옵션)
            if save_zip:
                with open(zip_filename, 'wb') as f:
                    f.write(response.content)
                print(f"ZIP 파일을 {zip_filename}에 저장했습니다")

            # ZIP 파일을 메모리에서 처리
            with zipfile.ZipFile(BytesIO(response.content)) as zip_file:
                # ZIP 파일 내의 XML 파일 찾기
                xml_filename = None
                for filename in zip_file.namelist():
                    if filename.endswith('.xml'):
                        xml_filename = filename
                        break

                if not xml_filename:
                    raise ValueError("ZIP 파일 내에 XML 파일이 없습니다")

                # XML 파일 읽기
                with zip_file.open(xml_filename) as xml_file:
                    xml_content = xml_file.read()

                    # XML 파일도 저장 (옵션)
                    if save_zip:
                        xml_save_name = xml_filename if xml_filename else 'corp_codes.xml'
                        with open(xml_save_name, 'wb') as f:
                            f.write(xml_content)
                        print(f"XML 파일을 {xml_save_name}에 저장했습니다")

                    return self.parse_xml_data(xml_content)

        except requests.exceptions.RequestException as e:
            print(f"API 요청 중 오류 발생: {e}")
            return None
        except Exception as e:
            print(f"데이터 처리 중 오류 발생: {e}")
            return None

    def parse_xml_data(self, xml_content):
        """XML 데이터를 파싱하여 기업 정보 추출"""
        try:
            root = ET.fromstring(xml_content)
            corp_list = []

            for corp in root.findall('list'):
                corp_info = {
                    'corp_code': corp.findtext('corp_code', ''),
                    'corp_name': corp.findtext('corp_name', ''),
                    'corp_eng_name': corp.findtext('corp_eng_name', ''),
                    'stock_code': corp.findtext('stock_code', ''),
                    'modify_date': corp.findtext('modify_date', '')
                }
                corp_list.append(corp_info)

            self.corp_codes = corp_list
            print(f"총 {len(corp_list)}개의 기업 정보를 가져왔습니다")
            return corp_list

        except ET.ParseError as e:
            print(f"XML 파싱 오류: {e}")
            return None

    def search_by_name(self, corp_name):
        """기업명으로 고유번호 검색"""
        if not self.corp_codes:
            print("먼저 download_corp_codes()를 실행하여 데이터를 다운로드하세요")
            return None

        results = []
        for corp in self.corp_codes:
            if corp_name.lower() in corp['corp_name'].lower():
                results.append(corp)

        return results

    def search_by_stock_code(self, stock_code):
        """종목코드로 고유번호 검색"""
        if not self.corp_codes:
            print("먼저 download_corp_codes()를 실행하여 데이터를 다운로드하세요")
            return None

        for corp in self.corp_codes:
            if corp['stock_code'] == stock_code:
                return corp

        return None

    def get_listed_companies(self):
        """상장 기업만 필터링 (종목코드가 있는 기업)"""
        if not self.corp_codes:
            print("먼저 download_corp_codes()를 실행하여 데이터를 다운로드하세요")
            return []

        listed = [corp for corp in self.corp_codes if corp['stock_code']]
        print(f"총 {len(listed)}개의 상장 기업이 있습니다")
        return listed

    def save_to_csv(self, filename='corp_codes.csv'):
        """기업 고유번호 데이터를 CSV 파일로 저장"""
        if not self.corp_codes:
            print("먼저 download_corp_codes()를 실행하여 데이터를 다운로드하세요")
            return False

        df = pd.DataFrame(self.corp_codes)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"데이터를 {filename}에 저장했습니다")
        return True

    def save_to_json(self, filename='corp_codes.json'):
        """기업 고유번호 데이터를 JSON 파일로 저장"""
        if not self.corp_codes:
            print("먼저 download_corp_codes()를 실행하여 데이터를 다운로드하세요")
            return False

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.corp_codes, f, ensure_ascii=False, indent=2)
        print(f"데이터를 {filename}에 저장했습니다")
        return True


def main():
    """메인 실행 함수"""
    # DARTCorpCode 인스턴스 생성
    dart = DARTCorpCode()

    # 전체 기업 고유번호 다운로드
    corp_codes = dart.download_corp_codes()

    if corp_codes:
        # 사용 예시 1: 기업명으로 검색
        print("\n=== 삼성전자 검색 ===")
        samsung_results = dart.search_by_name("삼성전자")
        for corp in samsung_results[:5]:  # 상위 5개만 출력
            print(f"기업명: {corp['corp_name']}, 고유번호: {corp['corp_code']}, 종목코드: {corp['stock_code']}")

        # 사용 예시 2: 종목코드로 검색
        print("\n=== 종목코드 005930 검색 ===")
        corp = dart.search_by_stock_code("005930")
        if corp:
            print(f"기업명: {corp['corp_name']}, 고유번호: {corp['corp_code']}")

        # 사용 예시 3: 상장 기업 정보
        print("\n=== 상장 기업 정보 ===")
        listed = dart.get_listed_companies()
        print(f"상장 기업 수: {len(listed)}")

        # 데이터 저장 (옵션)
        # dart.save_to_csv('data/corp_codes.csv')
        # dart.save_to_json('data/corp_codes.json')

        return dart
    else:
        print("기업 고유번호 데이터를 가져오는데 실패했습니다")
        return None


if __name__ == "__main__":
    dart_instance = main()

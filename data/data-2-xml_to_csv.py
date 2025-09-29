# -*- coding: utf-8 -*-
import xml.etree.ElementTree as ET
import pandas as pd
import os
import sys
from datetime import datetime

def xml_to_csv(xml_file_path, csv_file_path=None):
    """
    CORPCODE.xml 파일을 CSV 파일로 변환하는 함수
    
    Args:
        xml_file_path (str): 입력 XML 파일 경로
        csv_file_path (str): 출력 CSV 파일 경로 (None이면 자동 생성)
    
    Returns:
        pd.DataFrame: 변환된 데이터프레임
    """
    
    # CSV 파일 경로가 지정되지 않으면 자동 생성
    if csv_file_path is None:
        base_name = os.path.splitext(xml_file_path)[0]
        csv_file_path = f"{base_name}.csv"
    
    print(f"XML 파일을 읽는 중: {xml_file_path}")
    
    try:
        # XML 파일 파싱
        tree = ET.parse(xml_file_path)
        root = tree.getroot()
        
        # 데이터를 저장할 리스트
        data = []
        
        # 각 기업 정보 추출
        corp_list = root.findall('list')
        total_count = len(corp_list)
        
        print(f"총 {total_count:,}개의 기업 정보를 변환 중...")
        
        for idx, corp in enumerate(corp_list):
            corp_info = {
                'corp_code': corp.findtext('corp_code', '').strip(),
                'corp_name': corp.findtext('corp_name', '').strip(),
                'corp_eng_name': corp.findtext('corp_eng_name', '').strip(),
                'stock_code': corp.findtext('stock_code', '').strip(),
                'modify_date': corp.findtext('modify_date', '').strip()
            }
            data.append(corp_info)
            
            # 진행 상황 표시 (10000개마다)
            if (idx + 1) % 10000 == 0:
                progress = (idx + 1) / total_count * 100
                print(f"  진행률: {progress:.1f}% ({idx + 1:,}/{total_count:,})")
        
        # DataFrame으로 변환
        df = pd.DataFrame(data)
        
        # 데이터 정리
        # 빈 stock_code를 NaN으로 변경
        df['stock_code'] = df['stock_code'].replace('', None)
        df['stock_code'] = df['stock_code'].str.strip()
        
        # modify_date를 날짜 형식으로 변환 (YYYYMMDD -> YYYY-MM-DD)
        def format_date(date_str):
            if date_str and len(date_str) == 8:
                try:
                    return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
                except:
                    return date_str
            return date_str
        
        df['modify_date'] = df['modify_date'].apply(format_date)
        
        # 상장 여부 컬럼 추가
        df['is_listed'] = df['stock_code'].notna()
        
        # CSV 파일로 저장
        df.to_csv(csv_file_path, index=False, encoding='utf-8-sig')
        print(f"\nCSV 파일 저장 완료: {csv_file_path}")
        
        # 통계 정보 출력
        print("\n=== 변환 통계 ===")
        print(f"전체 기업 수: {len(df):,}")
        print(f"상장 기업 수: {df['is_listed'].sum():,}")
        print(f"비상장 기업 수: {(~df['is_listed']).sum():,}")
        
        # 파일 크기 정보
        xml_size = os.path.getsize(xml_file_path) / (1024 * 1024)  # MB
        csv_size = os.path.getsize(csv_file_path) / (1024 * 1024)  # MB
        print(f"\nXML 파일 크기: {xml_size:.2f} MB")
        print(f"CSV 파일 크기: {csv_size:.2f} MB")
        print(f"압축률: {(1 - csv_size/xml_size) * 100:.1f}%")
        
        return df
    
    except ET.ParseError as e:
        print(f"XML 파싱 오류: {e}")
        return None
    except Exception as e:
        print(f"오류 발생: {e}")
        return None


def analyze_csv(csv_file_path):
    """
    생성된 CSV 파일을 분석하는 함수
    
    Args:
        csv_file_path (str): CSV 파일 경로
    """
    print(f"\n=== CSV 파일 분석: {csv_file_path} ===")
    
    try:
        # CSV 파일 읽기
        df = pd.read_csv(csv_file_path, encoding='utf-8-sig')
        
        print(f"\n데이터프레임 정보:")
        print(f"- 행 수: {len(df):,}")
        print(f"- 열 수: {len(df.columns)}")
        print(f"- 열 목록: {', '.join(df.columns)}")
        
        print(f"\n데이터 타입:")
        for col in df.columns:
            print(f"- {col}: {df[col].dtype}")
        
        print(f"\n상위 5개 데이터:")
        print(df.head())
        
        # 상장 기업 샘플
        listed_companies = df[df['is_listed'] == True]
        if not listed_companies.empty:
            print(f"\n상장 기업 샘플 (5개):")
            print(listed_companies[['corp_code', 'corp_name', 'stock_code']].head())
        
        # 결측치 정보
        print(f"\n결측치 정보:")
        null_counts = df.isnull().sum()
        for col in df.columns:
            if null_counts[col] > 0:
                print(f"- {col}: {null_counts[col]:,}개 ({null_counts[col]/len(df)*100:.2f}%)")
        
        return df
        
    except Exception as e:
        print(f"CSV 파일 분석 중 오류 발생: {e}")
        return None


def main():
    """메인 실행 함수"""
    
    # 기본 파일 경로 설정
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    xml_file = os.path.join(project_root, "CORPCODE.xml")
    csv_file = os.path.join(project_root, "data", "CORPCODE.csv")
    
    # 명령줄 인자 처리
    if len(sys.argv) > 1:
        xml_file = sys.argv[1]
    if len(sys.argv) > 2:
        csv_file = sys.argv[2]
    
    # XML 파일 존재 확인
    if not os.path.exists(xml_file):
        print(f"오류: XML 파일을 찾을 수 없습니다: {xml_file}")
        print("data-1-financial_code.py를 먼저 실행하여 CORPCODE.xml 파일을 다운로드하세요.")
        return
    
    print(f"=== XML to CSV 변환 시작 ===")
    print(f"입력 파일: {xml_file}")
    print(f"출력 파일: {csv_file}")
    print()
    
    # 변환 시작 시간 기록
    start_time = datetime.now()
    
    # XML to CSV 변환
    df = xml_to_csv(xml_file, csv_file)
    
    if df is not None:
        # 변환 소요 시간 계산
        end_time = datetime.now()
        elapsed_time = (end_time - start_time).total_seconds()
        print(f"\n변환 완료! (소요 시간: {elapsed_time:.2f}초)")
        
        # CSV 파일 분석 (옵션)
        # analyze_csv(csv_file)
    else:
        print("변환 실패!")


if __name__ == "__main__":
    main()

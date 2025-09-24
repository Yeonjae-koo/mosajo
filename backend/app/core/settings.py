import requests
from typing import List, Dict, Any, Optional

DART_BASE = "https://opendart.fss.or.kr/api"

# 삼성전자 고유번호
corp_code = "00126380"

# 조회할 사업연도
bsns_year = "2023"

# 보고서 코드 (1분기: 11013, 반기: 11012, 3분기: 11014, 사업보고서: 11011)
reprt_code = "11011"

# 지표분류코드 (수익성: M210000, 안정성: M220000, 성장성: M230000, 활동성: M240000)
idx_cl_code = "M210000"


# API 요청 URL
url = f"https://opendart.fss.or.kr/api/fnlttCmpnyIndx.json"

# 요청 파라미터
params = {
    'crtfc_key': api_key,
    'corp_code': corp_code,
    'bsns_year': bsns_year,
    'reprt_code': reprt_code,
    'idx_cl_code': idx_cl_code,
}

# API 요청 보내기
response = requests.get(url, params=params)

# 응답 데이터 확인
if response.status_code == 200:
    data = response.json()
    if data['status'] == '000':
        for item in data['list']:
            print(f"계정명: {item['account_nm']}")
            print(f"값: {item['thstrm_amount']} 원")
            print("-" * 20)
    else:
        print(f"에러 메시지: {data['message']}")
else:
    print(f"API 요청 실패: {response.status_code}")

import os
import requests
import json
from dotenv import load_dotenv
from typing import Dict, Any, Optional, List

# .env 파일 경로 설정 (상대 경로)
# 이 스크립트 파일 위치를 기준으로 상위 4번 폴더에 있는 .env 파일을 찾습니다.
env_path = os.path.join('../../../..', '.env')
load_dotenv(dotenv_path=env_path)

API_KEY = os.getenv("DART_API_KEY")

# --- 설정 (Configuration) ---
SAMSUNG_CORP_CODE = ["00164742,00159023"]  # 조회할 회사 고유번호
YEAR = "2023"                 # 조회할 사업연도
REPORT_CODE = "11014"         # 3분기보고서(11014), 사업보고서(11011) 등

# 조회할 지표분류코드와 이름 매핑
INDICATOR_MAP = {
    "M210000": "수익성지표 (Profitability)",
    "M220000": "안정성지표 (Stability)",
    "M230000": "성장성지표 (Growth)",
    "M240000": "활동성지표 (Activity)",

}

def fetch_financial_indicators(
    api_key: str, 
    corp_code: str,
    bsns_year: str,
    reprt_code: str,
    idx_cl_code: str
) -> Optional[Dict[str, Any]]:
    """
    Open DART API를 호출하여 특정 회사의 재무 지표를 가져옵니다.
    """
    url = "https://opendart.fss.or.kr/api/fnlttCmpnyIndx.json"
    params = {
        'crtfc_key': api_key, 
        'corp_code': corp_code,
        'bsns_year': bsns_year,
        'reprt_code': reprt_code,
        'idx_cl_code': idx_cl_code, 
        #indicator_map 호출이없음
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        return data
    except requests.exceptions.RequestException as e:
        print(f"API 요청 중 에러가 발생했습니다: {e}")
        return None
    except ValueError:
        print("응답 받은 JSON 데이터를 파싱하는데 실패했습니다.")
        return None

def display_results(data: Dict[str, Any], indicator_name: str, corp_code: str):
    # 상태 체크
    if data.get("status") != "000":
        print(f"[{corp_code}] {indicator_name}: 상태 {data.get('status')} - {data.get('message')}")
        return
    rows = data.get("list") or []
    if not rows:
        return
    
    print(f"\n📊 [{corp_code}] {indicator_name} 결과")
    for item in rows:
        # 지표명, 당기, 전기, 전전기 값 추출
        label = item.get("idx_nm") or item.get("se") or "지표명 없음"
        ths   = item.get("thstrm_amount", "")
        frm   = item.get("frmtrm_amount", "")
        lwfr  = item.get("lwfr_amount", "")
        
        

def save_to_json(data: List[Dict[str, Any]], filename: str):
    """
    데이터를 JSON 파일로 저장합니다.
    """
    # 저장 경로를 현재 스크립트 파일 기준으로 설정
    current_dir = os.path.dirname(__file__)
    save_path = os.path.join(current_dir, filename)
    
    with open(save_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    # 최종 저장 완료 메시지는 유지하여 작업이 끝났음을 알립니다.
    print(f"✅ 데이터가 '{save_path}' 경로에 JSON 파일로 저장되었습니다.")


if __name__ == "__main__":
    if not API_KEY:
        print("🛑 에러: .env에 DART_API_KEY 없음")
        print(f"경로 확인: {env_path}")
    else:
        print(f"{YEAR}년 재무정보 조회를 시작합니다.\n")
        all_indicators_data: List[Dict[str, Any]] = []

        for corp in SAMSUNG_CORP_CODE:
            for code, name in INDICATOR_MAP.items():
                result = fetch_financial_indicators(
                    api_key=API_KEY,
                    corp_code=corp,
                    bsns_year=YEAR,
                    reprt_code=REPORT_CODE,
                    idx_cl_code=code,
                )
                if not result:
                    continue

                display_results(result, name, corp)

                if result.get("status") == "000" and result.get("list"):
                    # 메타 필드 주입(선택)
                    for row in result["list"]:
                        row["_corp_code"] = corp
                        row["_indicator_code"] = code
                        row["_indicator_name"] = name
                        row["_bsns_year"] = YEAR
                        row["_reprt_code"] = REPORT_CODE
                    all_indicators_data.extend(result["list"])

        if all_indicators_data:
            save_to_json(all_indicators_data, f"financials_{YEAR}.json")
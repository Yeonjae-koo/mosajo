# requirements:
# pip install python-dotenv requests pandas

import os
import time
import math
import itertools
from typing import Dict, List, Literal, Optional
import requests
import pandas as pd
from dotenv import load_dotenv

# 1) .env에서 API 키 로드 (예: DART_API_KEY=발급키40자리)
load_dotenv()
DART_API_KEY = os.getenv("DART_API_KEY")

if not DART_API_KEY:
    raise RuntimeError("환경변수 DART_API_KEY가 없습니다. .env에 DART_API_KEY=... 형태로 설정하세요.")

# 2) 입력: 회사명→고유번호 매핑
COMPANY_CODE_MAP: Dict[str, str] = {
    '삼성전자': '00126380', 'SK하이닉스': '00164779', '한미반도체': '00224151',
    '이수페타시스': '00100788', 'DB하이텍': '00101186', '이스트소프트': '00109033',
    '솔트룩스': '00725585', '마음AI': '01132644', '코난테크놀로지': '01257404',
    '폴라리스AI': '00100612', '두산로보틱스': '01150499', '레인보우로보틱스': '01111075',
    '유진로봇': '00100418', '티로보틱스': '00754877', '휴림로봇': '00100417',
    '셀트리온': '00701049', '삼성바이오로직스': '00877059', '유한양행': '00100452',
    'SK바이오팜': '01104860', '알테오젠': '01000854', 'LG에너지솔루션': '01257997',
    '삼성SDI': '00101700', '에코프로비엠': '00808889', '포스코퓨처엠': '00106439',
    'SK이노베이션': '00101676'
}

# 3) 파라미터 사전
REPRT_CODE_MAP: Dict[str, str] = {
    "Q1": "11013",  # 1분기보고서
    "H1": "11012",  # 반기보고서(누적)
    "Q3": "11014",  # 3분기보고서(누적)
    "FY": "11011",  # 사업보고서(연간, 통상 4분기 포함)
}

IDX_CL_CODES: Dict[str, str] = {
    "profitability": "M210000",  # 수익성지표
    "stability": "M220000",      # 안정성지표
    "growth": "M230000",         # 성장성지표
    "activity": "M240000",       # 활동성지표
}

# 4) 유틸: 100개 단위 배치 (다중회사 최대 100건 제한)
def chunked(seq: List[str], size: int = 100):
    for i in range(0, len(seq), size):
        yield seq[i:i+size]

# 5) API 호출 함수 (다중회사 주요 재무지표)
def fetch_company_indicators(
    corp_codes: List[str],
    bsns_year: int,
    reprt_code: str,      # "11013"/"11012"/"11014"/"11011"
    idx_cl_code: str,     # "M210000"/"M220000"/"M230000"/"M240000"
    pause_sec: float = 0.2
) -> pd.DataFrame:
    """
    OpenDART DS003: fnlttCmpnyIndx.json 호출하여 다중회사 주요 재무지표 수집.
    """
    endpoint = "https://opendart.fss.or.kr/api/fnlttCmpnyIndx.json"
    rows: List[pd.DataFrame] = []

    # 100개 제한 대응
    for batch in chunked(corp_codes, 100):
        params = {
            "crtfc_key": DART_API_KEY,
            "corp_code": ",".join(batch),  # 다중회사: 콤마 구분
            "bsns_year": str(bsns_year),
            "reprt_code": reprt_code,
            "idx_cl_code": idx_cl_code,
        }
        resp = requests.get(endpoint, params=params, timeout=20)
        data = resp.json()

        status = data.get("status")
        if status != "000":
            # 조회된 데이터 없음(013) 등은 빈 DF로 처리
            if status == "013":
                continue
            # 그 외 에러는 메시지 포함하여 예외
            raise RuntimeError(f"OpenDART error status={status}, message={data.get('message')}")

        items = data.get("list", [])
        if not items:
            continue
        df = pd.DataFrame(items)
        # 타입 표준화
        df["bsns_year"] = df.get("bsns_year", None)
        df["reprt_code"] = reprt_code
        df["idx_cl_code"] = idx_cl_code
        rows.append(df)

        time.sleep(pause_sec)

    if not rows:
        return pd.DataFrame(columns=[
            "bsns_year","corp_code","stock_code","reprt_code",
            "idx_cl_code","idx_cl_nm","idx_code","idx_nm","idx_val"
        ])
    out = pd.concat(rows, ignore_index=True)

    # corp_name 부여
    code_to_name = {v:k for k,v in COMPANY_CODE_MAP.items()}
    out["corp_name"] = out["corp_code"].map(code_to_name).fillna("")

    # 분기 라벨(보고서 기준) 부여
    quarter_map = {
        "11013": "Q1",
        "11012": "H1",   # 누적(반기)
        "11014": "Q3",   # 누적(3분기)
        "11011": "Q4",   # 사업보고서 기반으로 Q4로 라벨링
    }
    out["quarter_label"] = out["reprt_code"].map(quarter_map)

    # 숫자 변환
    if "idx_val" in out.columns:
        out["idx_val"] = pd.to_numeric(out["idx_val"], errors="coerce")

    # 정렬
    out = out.sort_values(["corp_name","bsns_year","reprt_code","idx_code"], ignore_index=True)
    return out

# 6) 여러 지표분류/보고서 조합 수집
def collect_indicators_for_set(
    company_code_map: Dict[str, str],
    years: List[int],
    reprt_keys: List[Literal["Q1","H1","Q3","FY"]],
    idx_groups: List[Literal["profitability","stability","growth","activity"]],
    pause_sec: float = 0.2
) -> pd.DataFrame:
    corp_codes = [code for _, code in company_code_map.items()]
    all_frames: List[pd.DataFrame] = []

    for y in years:
        for rk in reprt_keys:
            reprt = REPRT_CODE_MAP[rk]
            for ig in idx_groups:
                idx_code = IDX_CL_CODES[ig]
                df = fetch_company_indicators(
                    corp_codes=corp_codes,
                    bsns_year=y,
                    reprt_code=reprt,
                    idx_cl_code=idx_code,
                    pause_sec=pause_sec
                )
                if df.empty:
                    continue
                # 지표 그룹명 부여
                df["idx_group"] = ig
                all_frames.append(df)

    if not all_frames:
        return pd.DataFrame(columns=[
            "bsns_year","corp_code","stock_code","reprt_code","quarter_label",
            "corp_name","idx_group","idx_cl_code","idx_cl_nm","idx_code","idx_nm","idx_val"
        ])
    return pd.concat(all_frames, ignore_index=True)

# 7) 예시 실행
if __name__ == "__main__":
    # 2024년, 2025년 데이터에서 Q1/H1/Q3/FY 조합으로 4개 지표분류 전체 수집
    years = [2024, 2025]
    reprt_keys = ["Q1","H1","Q3","FY"]
    idx_groups = ["profitability","stability","growth","activity"]

    df = collect_indicators_for_set(
        company_code_map=COMPANY_CODE_MAP,
        years=years,
        reprt_keys=reprt_keys,
        idx_groups=idx_groups,
        pause_sec=0.25
    )

    # 피벗 예시: 회사/연도/분기 × 지표명 ⇒ 지표값
    if not df.empty:
        wide = df.pivot_table(
            index=["corp_name","stock_code","bsns_year","quarter_label","idx_group"],
            columns=["idx_nm"],
            values="idx_val",
            aggfunc="first"
        ).reset_index()
        print("Wide shape:", wide.shape)

        wide.to_csv("dart_indicators_wide.csv", index=False, encoding="utf-8-sig")
        print("Saved: dart_indicators_wide.csv")
    else:
        print("조회 결과가 없습니다.")

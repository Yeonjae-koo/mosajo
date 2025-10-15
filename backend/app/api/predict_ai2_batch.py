# app/api/predict_ai2_batch.py
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional, List, Dict, Tuple
import os, re
import pandas as pd
import numpy as np

from app.db.db import get_connection
from app.ml.registry import registry

router = APIRouter(prefix="/api/ai2", tags=["ai2"])

# score 최신값만 유지: UNIQUE(stock_id) 전제
UPSERT_SCORE_SQL = """
INSERT INTO score (stock_id, stock_curr_per, stock_exp_per, stock_score, scored_at)
VALUES (%s, %s, %s, %s, NOW())
ON DUPLICATE KEY UPDATE
  stock_curr_per = VALUES(stock_curr_per),
  stock_exp_per  = VALUES(stock_exp_per),
  stock_score    = VALUES(stock_score),
  scored_at      = VALUES(scored_at)
"""

# ---------------------------
# 정규화 유틸
# ---------------------------
def _only_digits(v) -> Optional[str]:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, float):
        if not np.isfinite(v):
            return None
        return str(int(v))
    s = str(v).strip()
    if not s:
        return None
    s = re.sub(r"\D+", "", s)
    return s or None

def _canon_name(v) -> Optional[str]:
    """회사명 canonical key: 공백/괄호/기호 제거 + 소문자"""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    s = str(v).strip().lower()
    if not s:
        return None
    s = re.sub(r"[\s\(\)\[\]\{\}\-_/·∙・ㆍ·.,&+]+", "", s)
    return s or None

def _norm_corp_code_both(v) -> Tuple[Optional[str], Optional[str]]:
    """corp_code → (padded8, unpadded)"""
    d = _only_digits(v)
    if not d:
        return None, None
    padded = d.zfill(8)
    unpadded = d.lstrip("0") or "0"
    return padded, unpadded

def _norm_stock_code_both(v) -> Tuple[Optional[str], Optional[str]]:
    """stock_code → (padded6, unpadded)"""
    d = _only_digits(v)
    if not d:
        return None, None
    padded = d.zfill(6)
    unpadded = d.lstrip("0") or "0"
    return padded, unpadded

# ---------------------------
# 점수 계산
# ---------------------------
def _calc_score(expected_per, mean, std):
    """예측 PER가 업계 평균보다 높을수록 점수↑ (0~100 선형 스케일)
       ≤ -4σ → 0점, 평균 → 50점, ≥ +4σ → 100점
    """
    if expected_per is None or mean is None or std is None:
        return None
    try:
        std = float(std)
        if std <= 0.0 or not np.isfinite(std):
            return None

        mean = float(mean)
        expected = float(expected_per)

        # z-score 계산 (예측 PER 높을수록 점수↑)
        z = (expected - mean) / std

        # 선형 점수 매핑: -4σ→0, 0σ→50, +4σ→100
        score = 12.5 * (z + 4.0)  # 8σ 구간(−4~+4)을 0~100으로 매핑
        score = max(0.0, min(100.0, score))  # 0~100으로 제한

        return round(score, 2)
    except Exception:
        return None


# ---------------------------
# 사전 로드(매칭/통계 전부 메모리로)
# ---------------------------
def _load_maps(conn) -> Tuple[
    Dict[str, int], Dict[str, int], Dict[str, int], Dict[int, Tuple[Optional[float], Optional[float]]],
    Dict[str, int], Dict[str, int]
]:
    """
    corp_map: corp_code(8자리 또는 언패딩) -> stock_id
    code_map: stock_code(6자리 또는 언패딩) -> stock_id
    name_map: 원본/정규화 company_name -> stock_id
    stats_map: stock_id -> (mean, std)   (section.section_avg / section.section_StDev)
    sample_*: 디버그용 샘플 키
    """
    corp_map: Dict[str, int] = {}
    code_map: Dict[str, int] = {}
    name_map: Dict[str, int] = {}
    stats_map: Dict[int, Tuple[Optional[float], Optional[float]]] = {}
    sample_corp: Dict[str, int] = {}
    sample_code: Dict[str, int] = {}

    with conn.cursor() as cur:
        # 1) 종목 기본정보 로드
        cur.execute("""
            SELECT stock_id, stock_corp_code, stock_code, stock_name
            FROM stock
        """)
        for r in cur.fetchall():
            sid = r["stock_id"]

            # corp_code
            corp_p, corp_u = _norm_corp_code_both(r.get("stock_corp_code"))
            if corp_p:
                corp_map[corp_p] = sid
                if len(sample_corp) < 5:
                    sample_corp[corp_p] = sid
            if corp_u and corp_u != corp_p:
                corp_map[corp_u] = sid

            # stock_code
            code_p, code_u = _norm_stock_code_both(r.get("stock_code"))
            if code_p:
                code_map[code_p] = sid
                if len(sample_code) < 5:
                    sample_code[code_p] = sid
            if code_u and code_u != code_p:
                code_map[code_u] = sid

            # 회사명
            name_orig = r.get("stock_name")
            if name_orig:
                name_map[name_orig] = sid
                name_can = _canon_name(name_orig)
                if name_can and name_can not in name_map:
                    name_map[name_can] = sid

        # 2) 섹션 통계 로드 (업계 평균/표준편차)
        cur.execute("""
            SELECT st.stock_id, sec.section_avg AS mean, sec.section_StDev AS std
            FROM stock st
            LEFT JOIN section sec ON sec.section_id = st.section_id
        """)
        for r in cur.fetchall():
            stats_map[r["stock_id"]] = (r.get("mean"), r.get("std"))

    return corp_map, code_map, name_map, stats_map, sample_corp, sample_code

# ---------------------------
# 매칭 (메모리 맵만 사용)
# ---------------------------
def _lookup_stock_id(rowd: dict,
                     corp_map: Dict[str, int],
                     code_map: Dict[str, int],
                     name_map: Dict[str, int],
                     match_stats: Dict[str, int]) -> Optional[int]:
    # 1) corp_code
    corp_p, corp_u = _norm_corp_code_both(rowd.get("corp_code"))
    if corp_p and corp_p in corp_map:
        match_stats["corp_code"] += 1
        return corp_map[corp_p]
    if corp_u and corp_u in corp_map:
        match_stats["corp_code"] += 1
        return corp_map[corp_u]

    # 2) stock_code
    code_p, code_u = _norm_stock_code_both(rowd.get("stock_code"))
    if code_p and code_p in code_map:
        match_stats["stock_code"] += 1
        return code_map[code_p]
    if code_u and code_u in code_map:
        match_stats["stock_code"] += 1
        return code_map[code_u]

    # 3) company_name
    name_orig = rowd.get("company_name")
    if isinstance(name_orig, str) and name_orig in name_map:
        match_stats["company_name"] += 1
        return name_map[name_orig]
    name_can = _canon_name(name_orig)
    if name_can and name_can in name_map:
        match_stats["company_name"] += 1
        return name_map[name_can]

    return None

# ---------------------------
# 메인 엔드포인트
# ---------------------------
@router.post("/predict/csv/save_to_score")
def predict_csv_save_to_score(
    path: str = Query(..., description="서버(백엔드)에서 접근 가능한 CSV 경로 (예: ../ai-2/financial_data_2025_2Q_final.csv)"),
    model: str = Query("xgboost", description="xgboost | gboost"),
    chunk_size: int = Query(200, ge=10, le=2000, description="청크 사이즈(권장 100~500)"),
    conn = Depends(get_connection),
):
    # 0) 경로 검증
    abs_path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(abs_path):
        raise HTTPException(400, f"CSV 로드 실패: 파일 없음 → {abs_path}")

    # 1) 모델/피처
    key = "xgboost" if model.lower().startswith("xg") else "gboost"
    clf = registry.get(key)
    feats: Optional[List[str]] = registry.features(key)
    if clf is None or feats is None:
        raise HTTPException(500, f"{key} 모델/피처를 로드하지 못했습니다.")

    # 2) 맵/통계 로드
    corp_map, code_map, name_map, stats_map, sample_corp, sample_code = _load_maps(conn)

    # 3) CSV 로드 (필요 컬럼만) - per가 있으면 stock_curr_per로 저장
    usecols = list(set(["corp_code", "stock_code", "company_name", "per"] + feats))
    dtype_hint = {c: "string" for c in ["corp_code", "stock_code", "company_name"] if c in usecols}
    try:
        df = pd.read_csv(abs_path, usecols=usecols, dtype=dtype_hint)
    except ValueError:
        df = pd.read_csv(abs_path)
        missing = [c for c in feats if c not in df.columns]
        if missing:
            raise HTTPException(400, f"CSV에 필요한 컬럼이 없습니다: {missing}")
        df = df[[c for c in usecols if c in df.columns]]

    total = len(df)
    if total == 0:
        return {
            "model": key,
            "file": abs_path,
            "total_rows": 0,
            "saved_or_upserted": 0,
            "skipped_no_match": 0,
            "errors": 0,
            "chunk_size": chunk_size,
            "match_stats": {"corp_code": 0, "stock_code": 0, "company_name": 0},
            "map_sizes": {"corp_map": len(corp_map), "code_map": len(code_map), "name_map": len(name_map)},
            "map_samples": {"corp_keys": list(sample_corp.keys()), "code_keys": list(sample_code.keys())},
        }

    saved = 0
    skipped = 0
    errors = 0
    match_stats = {"corp_code": 0, "stock_code": 0, "company_name": 0}

    # 4) 청크 처리 + 예측
    for start in range(0, total, chunk_size):
        end = min(start + chunk_size, total)
        part = df.iloc[start:end].copy()

        # 예측
        try:
            X = part[feats].to_numpy(dtype=float)
            y_pred = clf.predict(X)
        except Exception:
            errors += (end - start)
            continue

        # executemany 업서트 파라미터 버퍼
        params: List[Tuple[int, Optional[float], float, Optional[float]]] = []

        # 매칭 + 점수 계산
        for i, (_, row) in enumerate(part.iterrows()):
            rowd = row.to_dict()
            stock_id = _lookup_stock_id(rowd, corp_map, code_map, name_map, match_stats)
            if not stock_id:
                skipped += 1
                continue

            # 예측값 가드
            try:
                val = float(y_pred[i])
            except Exception:
                errors += 1
                continue
            if not np.isfinite(val):
                skipped += 1
                continue
            expected_per = val

            # 현재 PER 있으면 함께 저장
            curr_per = None
            if "per" in part.columns:
                try:
                    curr = float(part.loc[part.index[i], "per"])
                    if np.isfinite(curr):
                        curr_per = curr
                except Exception:
                    curr_per = None

            mean, std = stats_map.get(stock_id, (None, None))
            stock_score = _calc_score(expected_per, mean, std)
            params.append((stock_id, curr_per, expected_per, stock_score))

        # DB 업서트 (배치) — 청크마다 실행(대용량 안전)
        if params:
            with conn.cursor() as cur:
                cur.executemany(UPSERT_SCORE_SQL, params)
            saved += len(params)
            conn.commit()  # 청크 커밋

    # 전체 커밋(이중 안전)
    try:
        conn.commit()
    except Exception:
        pass

    return {
        "model": key,
        "file": abs_path,
        "total_rows": total,
        "saved_or_upserted": saved,
        "skipped_no_match": skipped,
        "errors": errors,
        "chunk_size": chunk_size,
        "match_stats": match_stats,
        "map_sizes": {"corp_map": len(corp_map), "code_map": len(code_map), "name_map": len(name_map)},
        "map_samples": {"corp_keys": list(sample_corp.keys()), "code_keys": list(sample_code.keys())},
    }

from fastapi import FastAPI, Query, Depends, Path, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy import text
from app.db.db import get_connection


app = FastAPI(
    title="mosajo API", version="0.1.0", docs_url="/docs",redoc_url="/redoc",
)
# ========== CORS 설정 ==========
origins = [ # Origins list에 허용할 도메인 추가(프론트엔드 주소)
    "http://127.0.0.1:5173", "http://localhost:5173",
    "http://127.0.0.1:3000",  "http://localhost:3000",
    "http://127.0.0.1:8080", "http://localhost:8080",]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins + ["http://192.168.219.165:5173"],#유빈이것 /["http://192.168.219.183:5173"]내것,
    allow_credentials=True,
    allow_methods=["*"], #모든 HTTP 메서드 허용
    allow_headers=["*"], #모든 HTTP 헤더 허용
)

def get_conn():  # PyMySQL 커넥션 의존성(자동 close)
    conn = get_connection()
    try:
        yield conn
    finally:
        try:
            conn.close()
        except Exception:
            pass

#==========기본 엔드포인트(확인용)===========
@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")
@app.get("/health", tags=["meta"])
def livness():
    return {"status": "ok"}

# ========== 공통: 최신 점수 서브쿼리 문자열 ==========
# MySQL 8+ : 윈도우 함수 사용해 최신 점수 1행만 추출 (동시간대면 score_id 큰 것 우선)
LATEST_SCORE_CTE = """
WITH latest_score AS (
    SELECT
        sc.score_id, sc.stock_id, sc.stock_curr_per, sc.stock_exp_per, sc.stock_score, sc.scored_at,
        ROW_NUMBER() OVER (PARTITION BY sc.stock_id ORDER BY sc.scored_at DESC, sc.score_id DESC) AS rn
    FROM score sc
)
"""

#=========== API 엔드포인트 ===============
#) 테마별 랭킹
@app.get("/api/themes")
def list_themes(conn = Depends(get_conn)):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT theme_code, theme_name
            FROM theme
            WHERE theme_code IS NOT NULL
            ORDER BY theme_name ASC
        """)
        rows = cur.fetchall()
    return {"themes": rows}


#) 테마 랭킹
@app.get("/api/themes/{code}/rankings")
def theme_rankings(
    code: str = Path(..., description="테마 코드 (AI, SEMI, ROBOT, BIO, ENERGY, ALL)"),
    limit: int = Query(10, ge=1, le=50, description="최대 랭킹 개수"),
    conn = Depends(get_conn),
):
    code_up = code.upper()
    with conn.cursor() as cur:
        if code_up == "ALL":
            sql = """
            WITH latest_score AS (
                SELECT sc.*,
                       ROW_NUMBER() OVER (
                         PARTITION BY sc.stock_id
                         ORDER BY sc.scored_at DESC, sc.score_id DESC
                       ) AS rn
                FROM score sc
            )
            SELECT
                st.stock_id, st.stock_name, st.stock_code,
                ls.stock_score, ls.stock_curr_per, ls.stock_exp_per, ls.scored_at
            FROM stock st
            JOIN latest_score ls
              ON ls.stock_id = st.stock_id AND ls.rn = 1
            WHERE ls.stock_score IS NOT NULL
            ORDER BY ls.stock_score DESC, st.stock_name ASC
            LIMIT %s
            """
            cur.execute(sql, (limit,))
            rows = cur.fetchall()
            return {"theme": "ALL", "items": rows}
        # 특정 테마
        sql = """
        WITH latest_score AS (
            SELECT sc.*,
                   ROW_NUMBER() OVER (
                     PARTITION BY sc.stock_id
                     ORDER BY sc.scored_at DESC, sc.score_id DESC
                   ) AS rn
            FROM score sc
        )
        SELECT
            st.stock_id, st.stock_name, st.stock_code,
            ls.stock_score, ls.stock_curr_per, ls.stock_exp_per, ls.scored_at,
            t.theme_code, t.theme_name
        FROM theme t
        JOIN theme_stock ts ON ts.theme_id = t.theme_id
        JOIN stock st       ON st.stock_id = ts.stock_id
        JOIN latest_score ls
          ON ls.stock_id = st.stock_id AND ls.rn = 1
        WHERE t.theme_code = %s
          AND ls.stock_score IS NOT NULL
        ORDER BY ls.stock_score DESC, st.stock_name ASC
        LIMIT %s
        """
        cur.execute(sql, (code_up, limit))
        rows = cur.fetchall()
    return {"theme": code_up, "items": rows}

#) 검색 랭킹
@app.get("/api/search")
def search(
    q: str = Query(""),
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0),
    conn = Depends(get_conn),
):
    if not q:
        return {"query": q, "items": [], "total": 0, "limit": limit, "offset": offset}

    like = f"%{q}%"
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) as cnt FROM stock WHERE stock_name LIKE %s OR stock_code LIKE %s",
            (like, like)
        )
        total = cur.fetchone()["cnt"]

        cur.execute(
            """
            SELECT stock_id, stock_name, stock_code
            FROM stock
            WHERE stock_name LIKE %s OR stock_code LIKE %s
            ORDER BY stock_name ASC
            LIMIT %s OFFSET %s
            """,
            (like, like, limit, offset)
        )
        items = cur.fetchall()

    return {"query": q, "items": items, "total": total, "limit": limit, "offset": offset}

#) 상세조회 점수score 
@app.get("/api/stocks/{stock_id}/detail")
def stock_detail(stock_id: int, conn = Depends(get_conn)):
    with conn.cursor() as cur:
        sql = """
        WITH latest_score AS (
            SELECT sc.*,
                   ROW_NUMBER() OVER (
                     PARTITION BY sc.stock_id
                     ORDER BY sc.scored_at DESC, sc.score_id DESC
                   ) rn
            FROM score sc
        )
        SELECT
            st.stock_id, st.stock_corp_code, st.stock_name, st.stock_code,
            st.section_id, sec.section_name,
            ls.stock_score, ls.stock_curr_per, ls.stock_exp_per, ls.scored_at
        FROM stock st
        LEFT JOIN section sec ON sec.section_id = st.section_id
        LEFT JOIN latest_score ls
               ON ls.stock_id = st.stock_id AND ls.rn = 1
        WHERE st.stock_id = %s
        """
        cur.execute(sql, (stock_id,))
        base = cur.fetchone()
        if not base:
            raise HTTPException(status_code=404, detail="종목을 찾을 수 없습니다!")
        cur.execute("""
            SELECT t.theme_id, t.theme_code, t.theme_name
            FROM theme_stock ts
            JOIN theme t ON t.theme_id = ts.theme_id
            WHERE ts.stock_id=%s
            ORDER BY t.theme_name ASC
        """, (stock_id,))
        themes = cur.fetchall()
    return {"stock": base, "themes": themes}

#) 업계(섹션) 내 랭킹 - 동점은 같은 순위
@app.get("/api/stocks/{stock_id}/rank_in_section")
def stock_rank_in_section(stock_id: int, conn = Depends(get_conn)):
    with conn.cursor() as cur:
        sql = """
        WITH latest_score AS (
            SELECT sc.*,
                   ROW_NUMBER() OVER (
                     PARTITION BY sc.stock_id
                     ORDER BY sc.scored_at DESC, sc.score_id DESC
                   ) rn
            FROM score sc
        )
        SELECT * FROM (
            SELECT
                s.stock_id,
                s.stock_name,
                s.section_id,
                sec.section_name,
                ls.stock_score,
                DENSE_RANK() OVER (
                    PARTITION BY s.section_id
                    ORDER BY ls.stock_score DESC
                ) AS rank_in_section,
                COUNT(*) OVER (PARTITION BY s.section_id) AS total_in_section
            FROM stock s
            LEFT JOIN section sec ON sec.section_id = s.section_id
            LEFT JOIN latest_score ls
                   ON ls.stock_id = s.stock_id AND ls.rn = 1
            WHERE s.section_id IS NOT NULL AND ls.stock_score IS NOT NULL
        ) ranked
        WHERE ranked.stock_id = %s
        """
        cur.execute(sql, (stock_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="해당 종목의 섹션 랭킹 정보를 찾을 수 없습니다.")
    return {
        "stock_id": row["stock_id"],
        "stock_name": row["stock_name"],
        "section_id": row["section_id"],
        "section_name": row["section_name"],
        "rank_in_section": row["rank_in_section"],
        "total_in_section": row["total_in_section"],
        "stock_score": row["stock_score"],
    }

#) 정규분포도
@app.get("/api/stocks/{stock_id}/per_stats")
def stock_per_stats(stock_id: int, conn = Depends(get_conn)):
    with conn.cursor() as cur:
        sql = """
        WITH latest_score AS (
            SELECT sc.*,
                   ROW_NUMBER() OVER (
                     PARTITION BY sc.stock_id
                     ORDER BY sc.scored_at DESC, sc.score_id DESC
                   ) rn
            FROM score sc
        )
        SELECT
            st.stock_id, st.stock_name,
            ls.stock_curr_per AS current_per,
            ls.stock_exp_per  AS expected_per,
            st.section_id, sec.section_name,
            sec.section_avg   AS industry_mean_per,
            sec.section_StDev AS industry_std_per
        FROM stock st
        LEFT JOIN section sec ON sec.section_id = st.section_id
        LEFT JOIN latest_score ls
               ON ls.stock_id = st.stock_id AND ls.rn = 1
        WHERE st.stock_id = %s
        """
        cur.execute(sql, (stock_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="종목을 찾을 수 없습니다.")
        if row["section_id"] is not None:
            cur.execute("""
                WITH latest_score AS (
                    SELECT sc.*,
                           ROW_NUMBER() OVER (
                             PARTITION BY sc.stock_id
                             ORDER BY sc.scored_at DESC, sc.score_id DESC
                           ) rn
                    FROM score sc
                )
                SELECT COUNT(*) AS n_in_section
                FROM stock s
                LEFT JOIN latest_score ls
                       ON ls.stock_id = s.stock_id AND ls.rn = 1
                WHERE s.section_id = %s AND ls.stock_curr_per IS NOT NULL
            """, (row["section_id"],))
            n = cur.fetchone()["n_in_section"]
        else:
            n = 0
    return {
        "stock_id": row["stock_id"],
        "stock_name": row["stock_name"],
        "section_id": row["section_id"],
        "section_name": row["section_name"],
        "current_per": row["current_per"],
        "expected_per": row["expected_per"],
        "industry_mean_per": row["industry_mean_per"],
        "industry_std_per": row["industry_std_per"],
        "n_in_section": n,
    }

#===============DB 서버 ==================
@app.get("/health/db", tags=["meta"])
def health_db(conn = Depends(get_conn)):
    with conn.cursor() as cur:
        cur.execute("SELECT 1 AS result")
        row = cur.fetchone()
    return {"db_status": "ok" if row["result"] == 1 else "fail"}

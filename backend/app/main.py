from fastapi import FastAPI, Query, Depends, Path, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy import text
from app.db.db import get_connection


app = FastAPI(
    title="mosajo API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)
# ========== CORS 설정 ==========
# Origins list에 허용할 도메인 추가(프론트엔드 주소)
origins = [
    "http://127.0.0.1:5173", "http://localhost:5173",
    "http://127.0.0.1:3000",  "http://localhost:3000",
    "http://127.0.0.1:8080", "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"], #모든 HTTP 메서드 허용
    allow_headers=["*"], #모든 HTTP 헤더 허용
)
# PyMySQL 커넥션 의존성(자동 close)
def get_conn():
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

#=========== API 엔드포인트 ===============

#) 테마별 랭킹
@app.get("/api/themes")
def list_themes():
    return {
        "themes": [
            {"theme_code": "BIO", "theme_name": "바이오"},
            {"theme_code": "AI", "theme_name": "AI"},
            {"theme_code": "ROBOT", "theme_name": "로봇"},
            {"theme_code": "BIO", "theme_name": "바이오"},
            {"theme_code": "ENERGY", "theme_name": "전기차"},
        ]
    }

@app.get("/api/themes/{code}/rankings")
def theme_rankings(
    code: str = Path(..., description="테마 코드 (AI, SEMI, ROBOT, BIO, ENERGY, ALL)"),
    limit: int = Query(10, ge=1, le=50, description="최대 랭킹 개수"),
    conn = Depends(get_conn),
):
    if code.upper() == "ALL":
        sql = """
        WITH latest AS (
            SELECT stock_id, MAX(score_date) AS max_dt
            FROM score
            GROUP BY stock_id
        )
        SELECT st.stock_id, st.stock_name, st.stock_code,
               s.score_total, s.score_finance, s.score_news, s.score_date
        FROM score s
        JOIN latest l ON l.stock_id = s.stock_id AND l.max_dt = s.score_date
        JOIN stock st ON st.stock_id = s.stock_id
        ORDER BY s.score_total DESC, st.stock_name ASC
        LIMIT %s
        """
        with conn.cursor() as cur:
            cur.execute(sql, (limit,))
            rows = cur.fetchall()
        return {"theme": "ALL", "items": rows}

    sql = """
    WITH latest AS (
        SELECT stock_id, MAX(score_date) AS max_dt
        FROM score
        GROUP BY stock_id
    )
    SELECT st.stock_id, st.stock_name, st.stock_code,
           s.score_total, s.score_finance, s.score_news, s.score_date
    FROM theme t
    JOIN theme_stock ts ON ts.theme_id = t.theme_id
    JOIN stock st ON st.stock_id = ts.stock_id
    JOIN latest l ON l.stock_id = st.stock_id
    JOIN score s  ON s.stock_id = st.stock_id AND s.score_date = l.max_dt
    WHERE t.theme_code = %s
    ORDER BY s.score_total DESC, st.stock_name ASC
    LIMIT %s
    """
    with conn.cursor() as cur:
        cur.execute(sql, (code.upper(), limit))
        rows = cur.fetchall()
    return {"theme": code.upper(), "items": rows}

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

#) 상세조회 랭킹
@app.get("/api/stocks/{stock_id}/detail")
def stock_detail(stock_id: int, conn = Depends(get_conn),):
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM stock WHERE stock_id=%s", (stock_id,))
        base = cur.fetchone()
        if not base:
            raise HTTPException(status_code=404, detail="종목을 찾을 수 없습니다!")

        cur.execute("""
            SELECT score_id, score_total, score_finance, score_news, score_date
            FROM score
            WHERE stock_id=%s
            ORDER BY score_date DESC
            LIMIT 1
        """, (stock_id,))
        latest = cur.fetchone()

        cur.execute("""
            SELECT t.theme_code, t.theme_name
            FROM theme_stock ts
            JOIN theme t ON t.theme_id = ts.theme_id
            WHERE ts.stock_id=%s
        """, (stock_id,))
        themes = cur.fetchall()

    return {"stock": base, "latest_score": latest, "themes": themes}

#========================================


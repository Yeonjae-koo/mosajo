from fastapi import APIRouter


api_router = APIRouter()

# ===========1. 랜딩-테마목록==============
@api_router.get("/themes")
def list_themes():
    return{
        "themes": [
            {"theme_code": "ALL", "theme_name": "종합"},
            {"theme_code": "AI", "theme_name": "AI"},
            {"theme_code": "SEMI", "theme_name": "반도체"},
            {"theme_code": "BIO", "theme_name": "바이오"},
            {"theme_code": "ENERGY", "theme_name": "에너지"},
            {"theme_code": "AERO", "theme_name": "항공&우주"},
        ]
    }


# ===========2. 테마별 랭킹==============
@api_router.get("/themes/{theme_code}/rankings")
def rankings(theme_code: str, limit: int = 5):
    # mock data
    return {
        "theme": theme_code,
        "as_of_date": "2025-09-25",
        "items": [
            {
                "rank": 1,
                "stock_id": 101,
                "stock_name": "삼성전자",
                "stock_code": "005930",
                "score_total": 87.4,
                "score_finance": 55,
                "score_news": 32,
                "label": 3,
                "emoji": "🟢📈"
            }
        ],
        "limit": limit,
        "offset": 0,
        "total": 1
    }

# ===========3. 검색==============
api_router.get("/search")
def search(q: str, limit: int = 10, offset: int = 0):#q:검색어, limit:몇개, offset:몇번째부터
    # mock data
    return {
        "query": q,
        "items": [
            {"stock_id": 101, "stock_name": "삼성전자", "stock_code": "005930", "market": "KOSPI" }
        ],
        "total": 1,
        "limit": limit,
        "offset": 0
    }
# ===========3. 종목상세==============
@api_router.get("/stocks/{stock_id}/detail")
def stock_detail(stock_id: int, theme: str = "ALL"):
    return {
        "stock": {"stock_id": stock_id, "stock_name": "삼성전자", "stock_code": "005930"},
        "score": {
            "date": "2025-09-25",
            "score_finance": 55,
            "score_news": 32,
            "score_total": 87.4,
            "label": 3,
            "emoji": "🟢📈",
            "news_sentiment_icon": "🙂"
        },
        "rank_in_theme": {"theme": theme, "rank": 1, "total_in_theme": 100},
        "series": [
            {"date": "2025-09-20", "score_total": 81.2, "score_finance": 50, "score_news": 31, "label": 3},
            {"date": "2025-09-25", "score_total": 87.4, "score_finance": 55, "score_news": 32, "label": 3}
        ],
        "news_evidence": [
            {"news_id": 555, "title": "삼성, AI 반도체 투자", "url": "https://news.example/1", "reason": "매출 성장 기대"}
        ]
    }
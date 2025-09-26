from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse


from app.api.router import api_router


app = FastAPI(
    title="mosajo API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    #lifespan=lifespan,
)
# ========== CORS 설정 ==========
# Origins list에 허용할 도메인 추가(프론트엔드 주소)
origins = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://localhost:3000",
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"], #모든 HTTP 메서드 허용
    allow_headers=["*"], #모든 HTTP 헤더 허용
)

#==========엔드포인트===========

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url = "/docs")# 바로 docs로 이동

@app.get("/health", tags=["meta"])
def livness():
    return {"status": "ok"}

app.include_router(api_router, prefix="/api")

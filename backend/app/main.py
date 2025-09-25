from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.core.settings import settings
from app.api.router import api_router


app = FastAPI(
    title="mosajo API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    #lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url = "/docs")# 바로 docs로 이동

@app.get("/health", tags=["meta"])
def livness():
    return {"status": "ok"}

app.include_router(api_router, prefix="/api")

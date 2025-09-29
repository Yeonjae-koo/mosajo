# Mosajo

## Frontend 및 Backend 실행 방법

```bash
#백엔드
cd backend 
pip install uvicorn  # 의존성 설치 (처음 한 번만 실행하면 됨)
uvicorn app.main:app --reload  # 개발 서버 실행

#뉴스
pip install gnews pandas yfinance transformers

#프론트엔드
cd frontend
npm install   # 의존성 설치 (처음 한 번만 실행하면 됨)
npm install axios  # 의존성 설치 (처음 한 번만 실행하면 됨)
npm run dev   # 개발 서버 실행
frontend/.env #.env 파일 생성 후 VITE_API_BASE_URL 추가해야합니다.(노션 KEY에 올려놨어요.)
# Mosajo

## Frontend 및 Backend 실행 방법

```bash

IP 확인법 Mac ver. ipconfig getifaddr en0
#백엔드
cd backend 
pip install uvicorn  # 의존성 설치 (처음 한 번만 실행하면 됨)
uvicorn app.main:app --reload  # 개발 서버 실행
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload # 백엔드 서버 IP로 실행

#프론트엔드
cd frontend
npm install   # 의존성 설치 (처음 한 번만 실행하면 됨)
npm install axios  # 의존성 설치 (처음 한 번만 실행하면 됨)
npm i recharts  # 차트 라이브러리 설치 (처음 한 번만 실행하면 됨)
npm run dev   # 개발 서버 실행
npm run dev -- --host # 프론트엔드 ip로 접근
frontend/.env #.env 파일 생성 후 VITE_API_BASE_URL 추가해야합니다.(노션 KEY에 올려놨어요.)


#env 설정
MYSQL_HOST= 노션 KEY 페이지 GCPIP 참고
MYSQL_PORT=3306
MYSQL_USER=mosajoUser
MYSQL_PASSWORD= 노션 KEY 페이지 참고
MYSQL_DB=mosajoDB
MYSQL_TIMEZONE=Asia/Seoul

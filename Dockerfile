# mosajo/Dockerfile
FROM python:3.11-slim

# 1) 파이썬 런타임 기본 설정
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 2) 작업 디렉토리
WORKDIR /app

# 3) 의존성 먼저 복사 → 캐시 활용
COPY backend-requirements.txt /app/backend-requirements.txt
RUN pip install --no-cache-dir -r /app/backend-requirements.txt

# 4) 백엔드 코드만 이미지에 포함
COPY backend/ /app/

# 5) Cloud Run은 8080 포트를 기대
ENV PORT=8080

# 6) FastAPI 실행
#   - 백엔드 엔트리포인트가 backend/app/main.py라면: app.main:app
#   - 만약 backend/main.py(= /app/main.py)이면 아래 줄을 ["uvicorn","main:app",...] 로 바꿔줘.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]

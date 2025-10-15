# 📂 Mosajo 백엔드 프로젝트 구조
- 주요 페이지는 아래와 같이 구성되어 있습니다.
```bash

backend/
 ├── alembic/           #데이터베이스 마이그레이션 도구용 디렉터리. -> 추후 필요없으면 삭제 가능
 │   └── __init__.py                 
 ├── app/                #애플리케이션 소스 루트 패키지.      
 │   ├── api/      
 │   │   └── router.py   #FastAPI 라우터를 모아두는 곳 (규모 커질경우 main.py말고 나눌 예정)  
 │   │   └── predict_ai2_batch.py   #예측(PER)하고 점수까지 계산해 DB(score 테이블)에 업서트    
 │   ├── core/  
 │   │   ├──__init__.py   #__init__.py : 파이썬 패키지 인식용.
 │   │   └──settings.py   #settings.py : 환경변수/설정 관리(예: CORS, 프로젝트명 등)
 │   ├── db/  
 │   │   ├──__init__.py   ##__init__.py : 파이썬 패키지 인식용.
 │   │   └──db.py         #db.py : get_connection() 등을 제공
 │   ├── ml/  
 │   │   └──registry.py  #서버 호출 시 학습된 모델과 필요한 피처 목록을 메모리에 저장 
 │   ├── services/
 │   │   └──ingest/
 │   │       └──dart.py    #외부 데이터 수집/적재(ETL) 로직
 │   │   └──news/
 │   │       └──sentimens
 │   │          └──after    # 기업별 sentiments 수집 및 가중치 반영 문서
 │   │       └──sentiment_analysis.py    #뉴스 감성분석 로직 감성분석 모델 model="snunlp/KR-FinBert-SC" 
 │   │       └──sentiments_sum.csv    #기업별 분기별 sentiments 가중치 반영 총합
 ├── __init__.py
 ├── main.py    #FastAPI 앱 엔트리 포인트.앱 생성, CORS 설정, 헬스체크(/health) 
 │              #라우터include, 단일 파일 엔드포인트 구현
 └── tests 
     └── __init__.py   #테스트 코드 루트. 현재는 초기화 상태

2025.10.15 
- main.py 수정 각 api mysql문 소수점 2번째까지 나오도록
- predict_ai2_batch.py 
#CSV를 청크로 읽어 모델 예측 → stock 매칭 → 업계통계로 점수 계산 → score 테이블 업서트까지 자동 수행
- registry.py
#서버 최초 호출 시 학습된 모델(pkl)과 필요 피처 목록을 메모리에 로드해 두고, API에서 꺼내 쓰는 용도
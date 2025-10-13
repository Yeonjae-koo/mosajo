# 📂 Mosajo 백엔드 프로젝트 구조
- 주요 페이지는 아래와 같이 구성되어 있습니다.

backend/
 ├── alembic/           #데이터베이스 마이그레이션 도구용 디렉터리. -> 추후 필요없으면 삭제 가능
 │   └── __init__.py                 
 ├── app/                #애플리케이션 소스 루트 패키지.      
 │   ├── api/      
 │   │   └── router.py   #FastAPI 라우터를 모아두는 곳 (규모 커질경우 main.py말고 나눌 예정)     
 │   ├── core/  
 │   │   ├──__init__.py   #__init__.py : 파이썬 패키지 인식용.
 │   │   └──settings.py   #settings.py : 환경변수/설정 관리(예: CORS, 프로젝트명 등)
 │   ├── db/  
 │   │   ├──__init__.py   ##__init__.py : 파이썬 패키지 인식용.
 │   │   └──db.py         #db.py : get_connection() 등을 제공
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

2025.09.29. 
- sentiments 코드 일부 수정하였습니다.
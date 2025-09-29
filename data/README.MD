1. DART API KEY 발급

2. DART_API_KEY를 .env.local에 환경변수로 저장
- .env.local은 ./data 폴더 내부가 아닌 **루트 디렉토리**에 위치

3. ./data/data-1-financial_code.py
- DART에서 재무정보를 불러오기 위해서는 종목코드가 아닌 **고유 번호**로 검색함
- 고유번호는 DART 호출에만 이용됨
- 고유번호가 담긴 정보를 zip으로 다운받는 코드임
- 주기적으로 업데이트가 필요하나, 자주 변동되지 않음
- 설치한 라이브러리: zipfile36 (ZIP 파일 처리), xmltodict (XML 파싱)
- 이 코드를 실행하면 (1)corp_codes.zip과 (2)CORPCODE.xml이 나옵니다. (zip 압축 해제하면 xml 나옴)

4. ./data/data-2-xml_to_csv.py
- CORPCODE.xml은 보기 불편하니 csv로 변환
- is_listed = True인 종목들만 골라 listed_CORPCODE.csv로 저장 (비상장 종목을 제외함)

5. ./data/data-3-get_financial_info.py
- ./data/listed_CORPCODE.csv의 회사들에 대해서 기업 재무 정보를 가져오는 코드
- ./data/financial-data-listed.csv에 저장

6. ./data/data-4-market_capitalization.py
- 시가총액 불러오는 코드
- 결측치는 직접 구글 검색으로 채워넣음(두산로보틱스, 한미반도체)
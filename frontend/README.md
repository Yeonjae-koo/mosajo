# 📂 Mosajo 프로젝트 구조
- 주요 페이지는 아래와 같이 구성되어 있습니다.

frontend/
 ├── .env                       # 환경 변수 설정 (API 서버 주소)
 ├── index.html                 # 앱 진입 HTML
 ├── package.json               # 프로젝트 의존성 및 스크립트
 ├── vite.config.js             # Vite 설정 파일
 ├── tailwind.config.js         # TailwindCSS 설정
 ├── postcss.config.js          # PostCSS 설정
 ├── eslint.config.js           # ESLint 설정
 ├── public/                    # 정적 파일
 │    └── vite.svg
 └── src/                       # 소스 코드
      ├── App.jsx               # 앱 라우팅 및 전역 레이아웃
      ├── main.jsx              # React 엔트리 포인트
      ├── App.css, index.css    # 전역 스타일
      ├── assets/               # 이미지/리소스
      │    ├── logo.png
      │    └── react.svg
      └── pages/                # 주요 페이지 컴포넌트
           ├── Splash.jsx       # 스플래시 화면
           ├── P1List.jsx       # 종목 리스트 페이지
           ├── P2Search.jsx     # 종목 검색 페이지
           ├── P3Detail.jsx     # 종목 상세 페이지
           ├── Splash.css, P1List.css, P2Search.css, P3Detail.css  # 각 페이지 스타일


## 1. Splash.jsx
- 앱 최초 실행 시 표시되는 **스플래시 화면**.
- 로고, 서비스명(MOSAJO), 설명 텍스트, 로딩 스피너 표시.
- 1.2초 후 `onFinish` 콜백을 호출하여 다음 화면으로 이동:contentReference[oaicite:0]{index=0}.

---

## 2. P1List.jsx
- **메인 리스트 페이지**.
- 상단 탭: 종합 + 5개 테마(반도체, AI, 로봇, 바이오, 전기차).
- 각 테마별 종목 데이터를 정렬하여 표시, 종합 탭은 상위 10개 종목 랭킹으로 통합.
- 종목 항목: 순위, 종목명, 코드, 테마, 점수 + 이모지(👍👌👎).
- 점수는 `colorByScore` 로 색상 지정 (초록/노랑/빨강).
- 상단 우측 검색 아이콘 → P2Search로 이동:contentReference[oaicite:1]{index=1}.

---

## 3. P2Search.jsx
- **검색 페이지**.
- 종목명/코드 입력 시 실시간 자동완성 제공.
- 키보드 방향키(위/아래) 및 Enter 선택 지원.
- 최근 검색어 저장 (localStorage), 최대 10개 유지.
- 최근 검색어 삭제 및 전체 삭제 가능.
- 검색 결과 없을 시 “검색 결과가 없습니다” 안내 문구 표시:contentReference[oaicite:2]{index=2}.

---

## 4. P3Detail.jsx
- **상세 페이지 (종목별 분석)**.
- 상단: 뒤로가기 버튼 + 로고 Mosajo.
- **종목 타이틀 블록**: 종목명, 코드, 테마/순위 표시.
- **점수 카드 (summary-card)**  
  - 재무점수 / 뉴스온도 / 종합점수 3개 지표 표시.  
  - 점수 색상은 `colorByScore` 로 동적 반영 (초록/노랑/빨강).  
  - 종합점수 옆에는 추천 이모지 표시 (👍, 👌, 👎).  
- **주식 설명 카드 (summary-card-slim)**  
  - 단기 부담 요인, 긍정 요인/중장기 기대를 리스트로 표시.  
- **관련 뉴스 카드 (summary-card-slim)**  
  - 최신 뉴스 제목 목록 표시.  
  - 제목은 회색 텍스트, 오른쪽 📰 아이콘은 외부 기사 링크로 연결:contentReference[oaicite:3]{index=3}.

---

## 📌 전체 흐름
1. **Splash → P1List**  
   - 앱 시작 시 Splash 화면 노출 후 메인 리스트 페이지 진입.
2. **P1List → P2Search**  
   - 상단 검색 아이콘으로 검색 페이지 이동.
3. **P1List/P2Search → P3Detail**  
   - 종목을 선택하면 상세 페이지에서 점수, 설명, 뉴스 확인 가능.

# 📂 Mosajo 프로젝트 구조
- 주요 페이지는 아래와 같이 구성되어 있습니다.

frontend/
├── public/                         # 정적 리소스 (favicon, index.html 등)
├── src/
│   ├── api/                        # API 호출 관련 모듈 (axios 인스턴스 등)
│   ├── assets/                     # 이미지 및 아이콘 리소스
│   │   ├── logo.png                # 앱 로고
│   │   └── react.svg               # React 기본 아이콘
│   ├── components/                 # 공용 컴포넌트
│   │   └── PerDistributionChart.jsx  # PER 정규분포 시각화 컴포넌트
│   ├── pages/                      # 주요 페이지
│   │   ├── Splash.jsx / .css       # 초기 로딩화면
│   │   ├── P1List.jsx / .css       # 테마별 종목 리스트
│   │   ├── P2Search.jsx / .css     # 종목 검색 / 자동완성
│   │   └── P3Detail.jsx / .css     # 종목 상세 분석 페이지
│   ├── App.css / App.jsx           # 전체 라우팅 및 구조
│   ├── index.css                   # 전역 스타일
│   └── main.jsx                    # 앱 진입점 (ReactDOM.createRoot)
├── .env                            # 환경 변수 (VITE_API_BASE_URL 등)
├── .gitignore
├── eslint.config.js
├── postcss.config.js
├── tailwind.config.js
├── vite.config.js
├── package.json
└── README.md

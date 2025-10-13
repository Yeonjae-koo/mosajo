./ai-2

이 버전은 과적합 개선을 위해 Feature를 수정하고 중복 테마를 도입한 버전입니다.
다음 버전은 하이퍼 파라미터 튜닝한 모델이 될 예정입니다.

# model

- XGBoost
- GradientBoosting

# Feature & Target

1. 기업의 기본적인 건강 상태와 성과를 나타냅니다.
- total_assets (회사의 전체 규모)
- debt_ratio (재무 안정성)
- operating_income (핵심 영업 능력)
- roe (자본 대비 수익 창출 능력)
- revenue_growth (성장 모멘텀)
- total_sentiment_score (시장에 대한 비재무적 평가)

2. 기업의 가치를 평가하는 기준이 되는 외부 환경 정보입니다.
- industry (소속 산업)
- theme (관련 시장 테마)

# Data preprocessing

- 비상장/상장폐지 종목은 제외
- 10개 분기 (2023 1Q~2025 2Q)
- Feature 중 하나라도 결측치가 있는 행은 Drop
- 10개 분기 중 특정 분기의 데이터만 있는 기업은 학습에 활용
- 시계열적 요소는 고려하지 않음

# Python

- ai-*-*-xgboost.py : xgboost 모델
- ai-*-*-gradientboosting.py : gradientboosting 모델
- ai-1-train-*.py : 모델 학습용 파일
- ai-2-evaluate-*.py : 모델 평가용 파일
- ai-3-prediction-*.py : 동일 경로의 financial_data-predict.csv를 활용하여 예측하는 파일

# csv

- financial_data-predict.csv : 현재는 10개 기업의 2025 2Q 데이터가 수록되어 있음. 추후 25개로 확대 예정
- 기존에 선정했던 25개 기업 중 결측치가 있는 기업들이 있어 그대로 사용하기가 어려움. 25개 기업 재선정 필요.

# Models

- *-feature_cols.pkl : 모델 연산에 필요한 컬럼
- *-per_prediction_modle.pkl : 가중치가 포함된 모델 파일

# 백엔드 API 연동

- financial_data-predict.csv(임시)
- *-feature_cols.pkl
- *-per_prediction_modle.pkl
- ai-3-prediction-*.py
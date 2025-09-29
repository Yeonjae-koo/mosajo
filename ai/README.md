# Rules

- ./ai
- *.py 파일은 ai-1부터 오름차순으로 실행합니다.

# Files

1. ai-1-XGBoost-finacial_predict_model_create-20250930.py
- XGBoost 알고리즘 사용
- 모델 파일: XGBoost-financial_predict_model-20250930.pkl (루트 디렉토리)
- 평가
  모델 성능 요약:
  - Train R² Score: 0.9967 (매우 높은 적합도)
  - Test R² Score: 0.8176 (좋은 일반화 성능)
  - Test RMSE: 44,872,822,244,837원
  - Test MAPE: 149.31%

  주요 Feature:
  1. total_liabilities (42.88%)
  2. total_assets (31.89%)
  3. total_equity (6.98%)

2. ./ai/ai-1-GradientBoosting-finacial_predict_model_create-20250930.py
- GradientBoosting 알고리즘 사용
- 모델 파일: GradientBoosting-financial_predict_model-20250930 (루트 디렉토리)
- 평가
  모델 성능 요약:
  - Train R² Score: 0.9656
  - Test R² Score: 0.9451 (매우 높은 일반화 성능)
  - Test RMSE: 24,623,809,909,632원
  - Test MAPE: 937.36%

  주요 Feature:
  1. total_liabilities (24.52%)
  2. total_assets (20.89%)
  3. net_income_prev (17.99%)

3. model-evaluation-and-analysis.md
- XGBoost, GradientBoosting 두 모델 성능 비교 레포트

4. sample-financial_data_for_prediction.csv
- 모델 추론을 위한 가상의 회사 데이터 제작용 빈 파일

# 실제 활용 시

- 모델을 이용해 추론할 때, 직전 분기 재무정보, 해당 기간 뉴스 sentiment 수치(가중치 적용), 직전 시가총액 정보가 필요합니다.
- 기준
    실적 발표일: 1Q: 5/15, 2Q: 8/15, 3Q: 11/15, 4Q: 3/30
    분기 별 뉴스 수집 구간: 1Q: 4/1~5/15, 2Q: 5/16~8/15, 3Q: 8/16~11/15, 4Q: 11/16~3/31
    시가총액 기준일(종가): 1Q: 5/15, 2Q: 8/15, 3Q: 11/15, 4Q: 3/30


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

2. ./ai/ai-2-GradientBoosting-finacial_predict_model_create-20250930.py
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

## 추론

- 모델을 이용해 추론할 때, 직전 분기 재무정보, 해당 기간 뉴스 sentiment 수치(가중치 적용), 직전 시가총액 정보가 필요합니다.
- 기준
    실적 발표일: 1Q: 5/15, 2Q: 8/15, 3Q: 11/15, 4Q: 3/30
    분기 별 뉴스 수집 구간: 1Q: 4/1~5/15, 2Q: 5/16~8/15, 3Q: 8/16~11/15, 4Q: 11/16~3/31
    시가총액 기준일(종가): 1Q: 5/15, 2Q: 8/15, 3Q: 11/15, 4Q: 3/30

## sentiment 가중치 분석

- GPT-5-high 이용
- 프롬프트
    당신은 경제전문가이며, 주식 전문 투자자입니다. mosajo/backend/app/services/news/sentiments/before 이 폴더에 들어있는 csv 파일은 2023년 4월 1일부터 2025년 9월 30일까지의 뉴스를 “기업명”을 키워드로 검색하여 sentiment 분석한 결과입니다.
    1. 이 결과를, 뉴스 기사의 중요도에 따라 -1부터 1 사이의 값으로 sentiment 수치를 판단해 주세요. 기존의 csv파일의 각 행 우측에, 해당 행의 뉴스에 맞는 수치값으로 열을 추가해주세요. 긍정인 경우 0부터 1 사이의 값으로, 부정인 경우 -1부터 0의 값으로, 중립인 경우 0으로 수치를 표현하세요. 중요도가 클수록 절댓값이 커지게 하세요.
    2. 방금 판단한 수치를 바탕으로, 모든 기업들의 분기 별 sentiment 수치 총합을 계산한 뒤 이것을 mosajo/backend/app/services/news/sentiments/sentiments_sum.csv에 저장하세요. 이 csv에는 회사별 분기별 수치 총합이 기재되어야 합니다. 예를 들어 삼성전자 1Q 3.57점, 2Q -2.13점, 이런 식입니다. 이때, 분기별 뉴스 수집 구간은 다음과 같습니다. 1Q: 4월15일부터 5월15일, 2Q: 5월 16일부터 8월 15일, 3Q: 8월 16일부터 11월 15일, 4Q: 11월 16일부터 3월 31일 / 예를 들어 2024년 4월 15일 뉴스는 2024년 1분기 점수에 합산되어야 합니다. 2025년 2월 1일 뉴스는 2024년 4분기 점수에 합산되어야 합니다. 이 점에 유의하세요.
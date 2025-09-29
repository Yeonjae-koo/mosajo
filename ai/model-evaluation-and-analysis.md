1. XGBoost 모델
	•	Train R² Score: 0.9967
	•	훈련 데이터에 대해 매우 높은 적합도를 보여 과적합(overfitting) 가능성이 다소 있음.
	•	Test R² Score: 0.8176
	•	테스트 데이터에 대해 준수한 성능(약 82% 설명력).
	•	Test RMSE: 44.9조 원
	•	예측 오차의 절대 크기가 상당히 큼 (단위가 크기 때문일 수도 있음).
	•	Test MAPE: 149.31%
	•	평균 절대 백분율 오차가 매우 큼 → 실제 값 대비 예측 값이 크게 벗어나는 경우가 많다는 뜻.
	•	Feature 중요도
	•	total_liabilities (42.88%), total_assets (31.89%)에 지나치게 의존 → 변수 편중 현상.

👉 결론: R²는 양호하지만 MAPE가 지나치게 높아, 수치 예측의 실용성은 떨어짐. 특정 케이스에서 큰 예측 오차가 발생할 가능성이 큼.

⸻

2. GradientBoosting 모델
	•	Train R² Score: 0.9656
	•	훈련 데이터 적합도가 적절히 높음, 과적합 가능성은 낮음.
	•	Test R² Score: 0.9451
	•	테스트 데이터에서 매우 높은 성능(설명력 약 95%).
	•	Test RMSE: 24.6조 원
	•	XGBoost보다 오차 절대 크기는 작음.
	•	Test MAPE: 937.36%
	•	MAPE가 극단적으로 큼 → 일부 샘플(특히 값이 작은 표본)에서 예측 오류가 폭발적으로 발생했음을 시사.
	•	Feature 중요도
	•	total_liabilities (24.52%), total_assets (20.89%), net_income_prev (17.99%) 등 분산된 기여 → 비교적 다양한 특성을 활용.

👉 결론: R²와 RMSE 기준으로는 XGBoost보다 훨씬 우수하나, MAPE가 900% 이상이어서 작은 값에 대한 예측은 사실상 신뢰하기 어려움.

⸻

종합 해석
	•	R² 기준: GradientBoosting > XGBoost → 설명력 측면에서 우위.
	•	RMSE 기준: GradientBoosting > XGBoost → 절대 오차 크기도 더 작음.
	•	MAPE 기준: 둘 다 실무 적용에 취약 → 특히 GradientBoosting은 극단적으로 나쁨.
	•	실무 활용성:
	•	현재 상태에서는 두 모델 모두 “수치 크기와 분포 불균형” 때문에 신뢰성 떨어짐.
	•	데이터 스케일링, 로그 변환, 이상치 처리가 필요해 보임.
	•	단순히 R²로만 보면 GradientBoosting이 더 좋은 모델이지만, 실제 비즈니스 의사결정에 쓰려면 MAPE 문제를 해결해야 함.

⸻

👉 요약:
	•	GradientBoosting이 이론적으로는 더 좋은 모델 (높은 일반화 성능).
	•	그러나 MAPE가 너무 높아 신뢰성 부족 → 데이터 전처리 및 타겟 스케일링 필요.
	•	XGBoost는 상대적으로 안정적이지만, 여전히 MAPE가 100% 이상이므로 개선 없이는 실무 적용은 어려움.
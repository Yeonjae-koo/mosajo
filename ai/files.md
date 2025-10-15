저장되는 파일들
1. 모델 파일
LSTM: LSTM-per_prediction_model.h5 (Keras 모델 파일)
XGBoost: XGBoost-per_prediction_model.pkl
GradientBoosting: GradientBoosting-per_prediction_model.pkl
→ 학습된 모델의 가중치와 구조를 저장. 이걸로 나중에 예측할 수 있음
2. feature_cols.pkl (230행)
feature_cols = [
    'total_assets', 'total_liabilities', 'total_equity', 'revenue',
    'operating_income', 'net_income', 'cost_sold', 'expenses', 'revenue_prev',
    'operating_margin', 'roe', 'debt_ratio', 'revenue_growth',
    'total_sentiment_score', 'market_capitalization'
]
→ 어떤 순서로 feature를 넣어야 하는지 저장 → 예측할 때 이 순서대로 데이터를 넣어줘야 함
3. scaler_X.pkl (LSTM만 해당, 223행)
→ 학습 시 사용한 입력 데이터 정규화(StandardScaler) 정보 저장 → 예측 시 같은 방식으로 데이터를 정규화해야 함
4. scaler_y.pkl (LSTM만 해당, 226행)
→ 학습 시 사용한 출력 데이터(PER) 정규화 정보 저장 → 예측 결과를 원래 스케일로 되돌릴 때 필요
예측 시 사용 예시
import pickle
import numpy as np
from tensorflow import keras

# 1. 저장된 파일들 로드
model = keras.models.load_model('./ai/LSTM-per_prediction_model.h5')
with open('./ai/LSTM-scaler_X.pkl', 'rb') as f:
    scaler_X = pickle.load(f)
with open('./ai/LSTM-scaler_y.pkl', 'rb') as f:
    scaler_y = pickle.load(f)
with open('./ai/LSTM-feature_cols.pkl', 'rb') as f:
    feature_cols = pickle.load(f)

# 2. 새로운 데이터 준비 (feature_cols 순서대로!)
new_data = [...]  # 15개 feature 값

# 3. 정규화 및 예측
new_data_scaled = scaler_X.transform([new_data])
new_data_reshaped = new_data_scaled.reshape(1, 1, 15)
prediction_scaled = model.predict(new_data_reshaped)

# 4. 원래 스케일로 복원
per_prediction = scaler_y.inverse_transform(prediction_scaled)[0][0]
요약:
모델 파일 = 학습된 AI 두뇌
feature_cols.pkl = 데이터 입력 순서 가이드
scaler 파일 = 데이터 전처리 방법 (LSTM만)
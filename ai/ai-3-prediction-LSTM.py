import pandas as pd
import numpy as np
import pickle
import sys
import os

# TensorFlow 설정 (import 전에 설정)
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['TF_NUM_INTRAOP_THREADS'] = '1'
os.environ['TF_NUM_INTEROP_THREADS'] = '1'

import tensorflow as tf
from tensorflow import keras

# TensorFlow 스레드 설정
tf.config.threading.set_intra_op_parallelism_threads(1)
tf.config.threading.set_inter_op_parallelism_threads(1)

print("="*80)
print("LSTM 모델을 이용한 2025년 Q3 PER 예측")
print("="*80)

# 모델 로드
print("\n[1/4] 모델 로드 중...")
sys.stdout.flush()

try:
    model = keras.models.load_model('./ai/LSTM-per_prediction_model.h5')

    with open('./ai/LSTM-scaler_X.pkl', 'rb') as f:
        scaler_X = pickle.load(f)

    with open('./ai/LSTM-scaler_y.pkl', 'rb') as f:
        scaler_y = pickle.load(f)

    with open('./ai/LSTM-feature_cols.pkl', 'rb') as f:
        feature_cols = pickle.load(f)

    print(f"✓ 모델 로드 완료")
    print(f"✓ Feature 개수: {len(feature_cols)}개")
except FileNotFoundError as e:
    print(f"✗ 에러: 모델 파일을 찾을 수 없습니다.")
    print(f"  {e}")
    print("\n먼저 ./ai/ai-1-train-LSTM.py를 실행하여 모델을 학습하세요.")
    sys.exit(1)

# 예측 데이터 로드
print("\n[2/4] 예측 데이터 로드 중...")
sys.stdout.flush()

try:
    df = pd.read_csv('./ai/financial_data-predict.csv')
    print(f"✓ 데이터 로드 완료: {df.shape}")
    print(f"✓ 기업 수: {len(df)}개")
except FileNotFoundError:
    print("✗ 에러: ./ai/financial_data-predict.csv 파일을 찾을 수 없습니다.")
    sys.exit(1)

# 데이터 전처리
print("\n[3/4] 데이터 전처리 및 예측 중...")
sys.stdout.flush()

# 필요한 feature만 추출
try:
    X_predict = df[feature_cols].values
    print(f"✓ Feature 추출 완료: {X_predict.shape}")
except KeyError as e:
    print(f"✗ 에러: 필요한 컬럼이 데이터에 없습니다.")
    print(f"  누락된 컬럼: {e}")
    sys.exit(1)

# 결측치 확인
if pd.DataFrame(X_predict).isnull().any().any():
    print("⚠ 경고: 데이터에 결측치가 있습니다. 예측 결과가 부정확할 수 있습니다.")

# 스케일링
X_predict_scaled = scaler_X.transform(X_predict)

# LSTM을 위해 3D로 reshape (samples, timesteps, features)
X_predict_lstm = X_predict_scaled.reshape(X_predict_scaled.shape[0], 1, X_predict_scaled.shape[1])

print("✓ 스케일링 및 reshape 완료")

# 예측 수행
y_pred_scaled = model.predict(X_predict_lstm, verbose=0).ravel()

# 역변환
y_pred = scaler_y.inverse_transform(y_pred_scaled.reshape(-1, 1)).ravel()

print("✓ 예측 완료!")

# 결과 출력
print("\n[4/4] 예측 결과")
print("="*80)

results = pd.DataFrame({
    'company_name': df['company_name'],
    'year': df['year'],
    'quarter': df['quarter'],
    'predicted_next_quarter': df.apply(
        lambda row: f"{row['year']}Q{int(row['quarter'].replace('Q', '')) + 1}"
        if row['quarter'] != 'Q4'
        else f"{row['year'] + 1}Q1",
        axis=1
    ),
    'predicted_per': y_pred
})

print("\n2025년 Q3 예상 PER (LSTM 모델):")
print("-"*80)
for idx, row in results.iterrows():
    print(f"{row['company_name']:20s} | {row['predicted_next_quarter']:8s} | PER: {row['predicted_per']:7.2f}")

# 결과 저장
output_file = './ai/prediction_result-LSTM.csv'
results.to_csv(output_file, index=False, encoding='utf-8-sig')
print("\n" + "="*80)
print(f"✓ 결과 저장 완료: {output_file}")
print("="*80)

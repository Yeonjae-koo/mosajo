import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import os
import sys

# TensorFlow 설정 (import 전에 설정)
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['TF_NUM_INTRAOP_THREADS'] = '1'
os.environ['TF_NUM_INTEROP_THREADS'] = '1'

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
import pickle

# TensorFlow 스레드 설정
tf.config.threading.set_intra_op_parallelism_threads(1)
tf.config.threading.set_inter_op_parallelism_threads(1)

# 랜덤 시드 설정
np.random.seed(42)
tf.random.set_seed(42)

print("="*80)
print("LSTM 모델 학습 시작")
print("="*80)
print("\n[1/7] 데이터 로드 중...")
sys.stdout.flush()
df = pd.read_csv('./data/financial_data-remove.csv')

print(f"✓ 데이터 로드 완료: {df.shape}")
sys.stdout.flush()

# feature 컬럼들
feature_cols = [
    'total_assets', 'total_liabilities', 'total_equity', 'revenue',
    'operating_income', 'net_income', 'cost_sold', 'expenses', 'revenue_prev',
    'operating_margin', 'roe', 'debt_ratio', 'revenue_growth',
    'total_sentiment_score', 'market_capitalization'
]

print("\n[2/7] 데이터 전처리 중...")
sys.stdout.flush()

# 필요한 컬럼만 선택
required_cols = ['company_name', 'year', 'quarter'] + feature_cols + ['per']
df = df[required_cols].copy()

# 결측치 제거
before_nan = len(df)
df = df.dropna()
after_nan = len(df)
print(f"✓ 결측치 제거: {before_nan} → {after_nan} (제거: {before_nan - after_nan})")
sys.stdout.flush()

# 분기를 숫자로 변환 (Q1=1, Q2=2, Q3=3, Q4=4)
df['quarter_num'] = df['quarter'].str.replace('Q', '').astype(int)

# 시계열 순서로 정렬
df = df.sort_values(['company_name', 'year', 'quarter_num']).reset_index(drop=True)

print("\n[3/7] 학습 데이터 생성 중 (전 분기 → 다음 분기 매칭)...")
sys.stdout.flush()

# 전 분기 feature로 다음 분기 per 예측을 위한 데이터 준비
X_list = []
y_list = []

companies = df['company_name'].unique()
print(f"총 {len(companies)}개 회사 처리 중...", end='', flush=True)

for idx, company in enumerate(companies):
    if (idx + 1) % 10 == 0:
        print(f"\r총 {len(companies)}개 회사 처리 중... ({idx + 1}/{len(companies)})", end='', flush=True)

    company_df = df[df['company_name'] == company].reset_index(drop=True)

    # 전 분기 feature -> 다음 분기 target 매칭
    for i in range(len(company_df) - 1):
        X_list.append(company_df.loc[i, feature_cols].values)
        y_list.append(company_df.loc[i + 1, 'per'])

print(f"\r✓ {len(companies)}개 회사 처리 완료                    ")
sys.stdout.flush()

X = np.array(X_list)
y = np.array(y_list)

print(f"✓ 학습 샘플 생성 완료: {len(X)}개")
print(f"✓ Feature 개수: {X.shape[1]}개")
sys.stdout.flush()

print("\n[4/7] Train/Test 분할 및 스케일링 중...")
sys.stdout.flush()

# Train/Test 분할 (80:20)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, shuffle=True
)

print(f"✓ Train 샘플: {len(X_train)}개")
print(f"✓ Test 샘플: {len(X_test)}개")
sys.stdout.flush()

# 스케일링
scaler_X = StandardScaler()
scaler_y = StandardScaler()

X_train_scaled = scaler_X.fit_transform(X_train)
X_test_scaled = scaler_X.transform(X_test)

y_train_scaled = scaler_y.fit_transform(y_train.reshape(-1, 1)).ravel()
y_test_scaled = scaler_y.transform(y_test.reshape(-1, 1)).ravel()

# LSTM을 위해 3D로 reshape (samples, timesteps, features)
# 시계열을 무시하므로 timesteps=1
X_train_lstm = X_train_scaled.reshape(X_train_scaled.shape[0], 1, X_train_scaled.shape[1])
X_test_lstm = X_test_scaled.reshape(X_test_scaled.shape[0], 1, X_test_scaled.shape[1])

print("✓ 스케일링 및 reshape 완료")
sys.stdout.flush()

print("\n[5/7] LSTM 모델 구축 중...")
sys.stdout.flush()

# LSTM 모델 구축
model = Sequential([
    LSTM(128, activation='relu', return_sequences=True, input_shape=(1, len(feature_cols))),
    Dropout(0.2),
    LSTM(64, activation='relu', return_sequences=True),
    Dropout(0.2),
    LSTM(32, activation='relu'),
    Dropout(0.2),
    Dense(16, activation='relu'),
    Dense(1)
])

model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.001),
    loss='mse',
    metrics=['mae']
)

print("✓ 모델 구조:")
model.summary()
sys.stdout.flush()

# 콜백 설정
early_stopping = EarlyStopping(
    monitor='val_loss',
    patience=20,
    restore_best_weights=True,
    verbose=1
)

reduce_lr = ReduceLROnPlateau(
    monitor='val_loss',
    factor=0.5,
    patience=10,
    min_lr=1e-7,
    verbose=1
)

print("\n[6/7] 모델 학습 중 (최대 200 epoch, early stopping 적용)...")
print("=" * 80)
sys.stdout.flush()

# 모델 학습
history = model.fit(
    X_train_lstm, y_train_scaled,
    validation_split=0.2,
    epochs=200,
    batch_size=32,
    callbacks=[early_stopping, reduce_lr],
    verbose=1
)

print("=" * 80)
print("✓ 학습 완료!")
sys.stdout.flush()

print("\n[7/7] 모델 평가 중...")
sys.stdout.flush()
y_train_pred_scaled = model.predict(X_train_lstm).ravel()
y_test_pred_scaled = model.predict(X_test_lstm).ravel()

# 역변환
y_train_pred = scaler_y.inverse_transform(y_train_pred_scaled.reshape(-1, 1)).ravel()
y_test_pred = scaler_y.inverse_transform(y_test_pred_scaled.reshape(-1, 1)).ravel()

# 평가 지표 계산
train_mae = mean_absolute_error(y_train, y_train_pred)
train_rmse = np.sqrt(mean_squared_error(y_train, y_train_pred))
train_r2 = r2_score(y_train, y_train_pred)

test_mae = mean_absolute_error(y_test, y_test_pred)
test_rmse = np.sqrt(mean_squared_error(y_test, y_test_pred))
test_r2 = r2_score(y_test, y_test_pred)

print("\n=== Training Set Performance ===")
print(f"MAE: {train_mae:.4f}")
print(f"RMSE: {train_rmse:.4f}")
print(f"R2: {train_r2:.4f}")

print("\n=== Test Set Performance ===")
print(f"MAE: {test_mae:.4f}")
print(f"RMSE: {test_rmse:.4f}")
print(f"R2: {test_r2:.4f}")

# 모델 저장
print("\n모델 및 스케일러 저장 중...")
sys.stdout.flush()

model.save('./ai/LSTM-per_prediction_model.h5')

# 스케일러 저장
with open('./ai/LSTM-scaler_X.pkl', 'wb') as f:
    pickle.dump(scaler_X, f)

with open('./ai/LSTM-scaler_y.pkl', 'wb') as f:
    pickle.dump(scaler_y, f)

# Feature 컬럼 저장
with open('./ai/LSTM-feature_cols.pkl', 'wb') as f:
    pickle.dump(feature_cols, f)

print("✓ 모델 및 스케일러 저장 완료!")
print("\n저장된 파일:")
print("- ./ai/LSTM-per_prediction_model.h5")
print("- ./ai/LSTM-scaler_X.pkl")
print("- ./ai/LSTM-scaler_y.pkl")
print("- ./ai/LSTM-feature_cols.pkl")
print("\n" + "=" * 80)
print("LSTM 모델 학습 완료!")
print("=" * 80)
sys.stdout.flush()

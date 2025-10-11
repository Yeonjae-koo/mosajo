import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import pickle
import sys

# 랜덤 시드 설정
np.random.seed(42)

print("="*80)
print("GradientBoosting 모델 학습 시작")
print("="*80)
print("\n[1/6] 데이터 로드 중...")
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

print("\n[2/6] 데이터 전처리 중...")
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

print("\n[3/6] 학습 데이터 생성 중 (전 분기 → 다음 분기 매칭)...")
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

print("\n[4/6] Train/Test 분할 중...")
sys.stdout.flush()

# Train/Test 분할 (80:20)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, shuffle=True
)

print(f"✓ Train 샘플: {len(X_train)}개")
print(f"✓ Test 샘플: {len(X_test)}개")
sys.stdout.flush()

print("\n[5/6] GradientBoosting 모델 학습 중 (최대 500 estimators, early stopping 적용)...")
print("=" * 80)
print("학습 진행 상황 (각 estimator마다 출력):")
sys.stdout.flush()

# GradientBoosting 모델 구축 및 학습
model = GradientBoostingRegressor(
    n_estimators=500,
    learning_rate=0.05,
    max_depth=7,
    min_samples_split=5,
    min_samples_leaf=2,
    subsample=0.8,
    max_features='sqrt',
    random_state=42,
    verbose=1,
    validation_fraction=0.2,
    n_iter_no_change=50,
    tol=1e-4
)

model.fit(X_train, y_train)

print("=" * 80)
print("✓ 학습 완료!")
sys.stdout.flush()

print("\n[6/6] 모델 평가 중...")
sys.stdout.flush()

# 예측
y_train_pred = model.predict(X_train)
y_test_pred = model.predict(X_test)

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

# Feature importance 출력
print("\n=== Feature Importance ===")
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False)
print(feature_importance.to_string(index=False))

# 모델 저장
print("\n모델 저장 중...")
sys.stdout.flush()

with open('./ai/GradientBoosting-per_prediction_model.pkl', 'wb') as f:
    pickle.dump(model, f)

# Feature 컬럼 저장
with open('./ai/GradientBoosting-feature_cols.pkl', 'wb') as f:
    pickle.dump(feature_cols, f)

print("✓ 모델 저장 완료!")
print("\n저장된 파일:")
print("- ./ai/GradientBoosting-per_prediction_model.pkl")
print("- ./ai/GradientBoosting-feature_cols.pkl")
print("\n" + "=" * 80)
print("GradientBoosting 모델 학습 완료!")
print("=" * 80)
sys.stdout.flush()

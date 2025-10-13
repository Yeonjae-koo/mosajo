import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import pickle
import sys

np.random.seed(42)

print("="*80)
print("GradientBoosting 모델 학습 시작 (AI-2)")
print("="*80)
print("\n[1/6] 데이터 로드 중...")
sys.stdout.flush()
df = pd.read_csv('./data/financial_data-remove-2.csv')

print(f"✓ 데이터 로드 완료: {df.shape}")
sys.stdout.flush()

feature_cols = [
    'total_assets',
    'debt_ratio',
    'operating_income',
    'roe',
    'revenue_growth',
    'total_sentiment_score'
]

print("\n[2/6] 데이터 전처리 중...")
sys.stdout.flush()

required_cols = ['company_name', 'year', 'quarter'] + feature_cols + ['per']
df = df[required_cols].copy()

before_nan = len(df)
df = df.dropna()
after_nan = len(df)
print(f"✓ 결측치 제거: {before_nan} → {after_nan} (제거: {before_nan - after_nan})")
sys.stdout.flush()

df['quarter_num'] = df['quarter'].str.replace('Q', '').astype(int)

df = df.sort_values(['company_name', 'year', 'quarter_num']).reset_index(drop=True)

print("\n[3/6] 학습 데이터 생성 중 (현재 분기 feature → 현재 분기 PER 매칭)...")
sys.stdout.flush()

X = df[feature_cols].values
y = df['per'].values

print(f"✓ 학습 샘플 생성 완료: {len(X)}개")
print(f"✓ Feature 개수: {X.shape[1]}개")
print(f"✓ Features: {feature_cols}")
sys.stdout.flush()

print("\n[4/6] Train/Test 분할 중...")
sys.stdout.flush()

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, shuffle=True
)

print(f"✓ Train 샘플: {len(X_train)}개")
print(f"✓ Test 샘플: {len(X_test)}개")
sys.stdout.flush()

print("\n[5/6] GradientBoosting 모델 학습 중...")
print("=" * 80)
sys.stdout.flush()

model = GradientBoostingRegressor(
    n_estimators=300,
    learning_rate=0.05,
    max_depth=7,
    min_samples_split=5,
    min_samples_leaf=3,
    subsample=0.8,
    max_features='sqrt',
    alpha=0.9,
    random_state=42,
    validation_fraction=0.2,
    n_iter_no_change=50,
    verbose=1
)

model.fit(X_train, y_train)

print("=" * 80)
print("✓ 학습 완료!")
print(f"✓ 실제 사용된 estimators: {model.n_estimators_}")
sys.stdout.flush()

print("\n[6/6] 모델 평가 중...")
sys.stdout.flush()

y_train_pred = model.predict(X_train)
y_test_pred = model.predict(X_test)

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

print("\n=== Feature Importance ===")
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False)
print(feature_importance.to_string(index=False))

print("\n=== Training Progress ===")
print(f"Train Score: {model.train_score_[-1]:.4f}")
if hasattr(model, 'validation_score_') and len(model.validation_score_) > 0:
    print(f"Validation Score: {model.validation_score_[-1]:.4f}")

    best_iteration = np.argmax(model.validation_score_)
    print(f"Best Iteration: {best_iteration + 1}")
    print(f"Best Validation Score: {model.validation_score_[best_iteration]:.4f}")

print("\n모델 저장 중...")
sys.stdout.flush()

with open('./ai-2/gradientboosting-per_prediction_model.pkl', 'wb') as f:
    pickle.dump(model, f)

with open('./ai-2/gradientboosting-feature_cols.pkl', 'wb') as f:
    pickle.dump(feature_cols, f)

print("✓ 모델 저장 완료!")
print("\n저장된 파일:")
print("- ./ai-2/gradientboosting-per_prediction_model.pkl")
print("- ./ai-2/gradientboosting-feature_cols.pkl")
print("\n" + "=" * 80)
print("GradientBoosting 모델 학습 완료!")
print("=" * 80)
sys.stdout.flush()
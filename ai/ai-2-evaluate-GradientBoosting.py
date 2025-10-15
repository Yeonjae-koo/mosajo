import pandas as pd
import numpy as np
import pickle
import sys
from sklearn.model_selection import cross_val_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, mean_absolute_percentage_error
import matplotlib.pyplot as plt
import seaborn as sns

# 한글 폰트 설정
plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False

print("="*80)
print("GradientBoosting 모델 성능 평가")
print("="*80)

# 모델 로드
print("\n[1/5] 모델 로드 중...")
sys.stdout.flush()

try:
    with open('./ai/GradientBoosting-per_prediction_model.pkl', 'rb') as f:
        model = pickle.load(f)

    with open('./ai/GradientBoosting-feature_cols.pkl', 'rb') as f:
        feature_cols = pickle.load(f)

    print(f"✓ 모델 로드 완료")
    print(f"✓ Feature 개수: {len(feature_cols)}개")
except FileNotFoundError as e:
    print(f"✗ 에러: 모델 파일을 찾을 수 없습니다.")
    print(f"  {e}")
    sys.exit(1)

# 데이터 로드
print("\n[2/5] 데이터 로드 중...")
sys.stdout.flush()

try:
    df = pd.read_csv('./data/financial_data-remove.csv')
    print(f"✓ 데이터 로드 완료: {df.shape}")
except FileNotFoundError:
    print("✗ 에러: ./data/financial_data-remove.csv 파일을 찾을 수 없습니다.")
    sys.exit(1)

# 데이터 전처리
print("\n[3/5] 데이터 전처리 중...")
sys.stdout.flush()

required_cols = ['company_name', 'year', 'quarter'] + feature_cols + ['per']
df = df[required_cols].copy()
df = df.dropna()

df['quarter_num'] = df['quarter'].str.replace('Q', '').astype(int)
df = df.sort_values(['company_name', 'year', 'quarter_num']).reset_index(drop=True)

# 학습 데이터 생성
X_list = []
y_list = []

companies = df['company_name'].unique()
for company in companies:
    company_df = df[df['company_name'] == company].reset_index(drop=True)
    for i in range(len(company_df) - 1):
        X_list.append(company_df.loc[i, feature_cols].values)
        y_list.append(company_df.loc[i + 1, 'per'])

X = np.array(X_list)
y = np.array(y_list)

print(f"✓ 전체 샘플 수: {len(X)}개")

# 전체 데이터 평가
print("\n[4/5] 모델 평가 중...")
sys.stdout.flush()

y_pred = model.predict(X)

mae = mean_absolute_error(y, y_pred)
rmse = np.sqrt(mean_squared_error(y, y_pred))
r2 = r2_score(y, y_pred)
mape = mean_absolute_percentage_error(y, y_pred) * 100

print("\n=== 전체 데이터 성능 ===")
print(f"MAE (Mean Absolute Error):     {mae:.4f}")
print(f"RMSE (Root Mean Squared Error): {rmse:.4f}")
print(f"R² Score:                       {r2:.4f}")
print(f"MAPE (Mean Absolute % Error):   {mape:.2f}%")

# Cross-validation (n_iter_no_change 제거한 새 모델로 CV 수행)
print("\n=== 5-Fold Cross Validation ===")
from sklearn.ensemble import GradientBoostingRegressor

# CV용 새 모델 (n_iter_no_change 제거)
cv_model = GradientBoostingRegressor(
    n_estimators=model.n_estimators,
    learning_rate=model.learning_rate,
    max_depth=model.max_depth,
    min_samples_split=model.min_samples_split,
    min_samples_leaf=model.min_samples_leaf,
    subsample=model.subsample,
    max_features=model.max_features,
    random_state=42,
    verbose=0
)

cv_mae_scores = -cross_val_score(cv_model, X, y, cv=5, scoring='neg_mean_absolute_error')
cv_rmse_scores = np.sqrt(-cross_val_score(cv_model, X, y, cv=5, scoring='neg_mean_squared_error'))
cv_r2_scores = cross_val_score(cv_model, X, y, cv=5, scoring='r2')

print(f"CV MAE:  {cv_mae_scores.mean():.4f} (+/- {cv_mae_scores.std():.4f})")
print(f"CV RMSE: {cv_rmse_scores.mean():.4f} (+/- {cv_rmse_scores.std():.4f})")
print(f"CV R²:   {cv_r2_scores.mean():.4f} (+/- {cv_r2_scores.std():.4f})")

# Feature Importance
print("\n=== Feature Importance (Top 10) ===")
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False)

print(feature_importance.head(10).to_string(index=False))

# 시각화
print("\n[5/5] 시각화 생성 중...")
sys.stdout.flush()

fig, axes = plt.subplots(2, 2, figsize=(15, 12))

# 1. 실제 vs 예측 scatter plot
axes[0, 0].scatter(y, y_pred, alpha=0.5)
axes[0, 0].plot([y.min(), y.max()], [y.min(), y.max()], 'r--', lw=2)
axes[0, 0].set_xlabel('실제 PER')
axes[0, 0].set_ylabel('예측 PER')
axes[0, 0].set_title(f'실제 vs 예측 PER (R²={r2:.4f})')
axes[0, 0].grid(True, alpha=0.3)

# 2. 잔차 분포
residuals = y - y_pred
axes[0, 1].scatter(y_pred, residuals, alpha=0.5)
axes[0, 1].axhline(y=0, color='r', linestyle='--', lw=2)
axes[0, 1].set_xlabel('예측 PER')
axes[0, 1].set_ylabel('잔차 (실제 - 예측)')
axes[0, 1].set_title('잔차 플롯')
axes[0, 1].grid(True, alpha=0.3)

# 3. Feature Importance
top_features = feature_importance.head(10)
axes[1, 0].barh(range(len(top_features)), top_features['importance'])
axes[1, 0].set_yticks(range(len(top_features)))
axes[1, 0].set_yticklabels(top_features['feature'])
axes[1, 0].set_xlabel('Importance')
axes[1, 0].set_title('Feature Importance (Top 10)')
axes[1, 0].invert_yaxis()

# 4. 오차 분포 히스토그램
axes[1, 1].hist(residuals, bins=50, edgecolor='black', alpha=0.7)
axes[1, 1].axvline(x=0, color='r', linestyle='--', lw=2)
axes[1, 1].set_xlabel('잔차')
axes[1, 1].set_ylabel('빈도')
axes[1, 1].set_title(f'잔차 분포 (MAE={mae:.4f})')
axes[1, 1].grid(True, alpha=0.3)

plt.tight_layout()
output_file = './ai/evaluation_result-GradientBoosting.png'
plt.savefig(output_file, dpi=150, bbox_inches='tight')
print(f"✓ 시각화 저장 완료: {output_file}")

# 상세 평가 결과 저장
evaluation_summary = pd.DataFrame({
    'Metric': ['MAE', 'RMSE', 'R²', 'MAPE (%)', 'CV MAE', 'CV RMSE', 'CV R²'],
    'Value': [
        mae, rmse, r2, mape,
        cv_mae_scores.mean(), cv_rmse_scores.mean(), cv_r2_scores.mean()
    ],
    'Std': [
        np.nan, np.nan, np.nan, np.nan,
        cv_mae_scores.std(), cv_rmse_scores.std(), cv_r2_scores.std()
    ]
})

csv_output = './ai/evaluation_summary-GradientBoosting.csv'
evaluation_summary.to_csv(csv_output, index=False, encoding='utf-8-sig')
print(f"✓ 평가 요약 저장 완료: {csv_output}")

print("\n" + "="*80)
print("GradientBoosting 모델 평가 완료!")
print("="*80)

import pandas as pd
import numpy as np
import pickle
import sys

print("="*80)
print("GradientBoosting 모델을 이용한 2025년 Q3 PER 예측")
print("="*80)

# 모델 로드
print("\n[1/4] 모델 로드 중...")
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
    print("\n먼저 ./ai/ai-1-train-GradientBoosting.py를 실행하여 모델을 학습하세요.")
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

# 예측 수행
y_pred = model.predict(X_predict)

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

print("\n2025년 Q3 예상 PER (GradientBoosting 모델):")
print("-"*80)
for idx, row in results.iterrows():
    print(f"{row['company_name']:20s} | {row['predicted_next_quarter']:8s} | PER: {row['predicted_per']:7.2f}")

# 결과 저장
output_file = './ai/prediction_result-GradientBoosting.csv'
results.to_csv(output_file, index=False, encoding='utf-8-sig')
print("\n" + "="*80)
print(f"✓ 결과 저장 완료: {output_file}")
print("="*80)

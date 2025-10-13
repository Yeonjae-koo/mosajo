import pandas as pd
import numpy as np
import pickle
import sys

print("="*80)
print("GradientBoosting 모델을 이용한 PER 예측 (AI-2)")
print("="*80)

print("\n[1/4] 모델 로드 중...")
sys.stdout.flush()

try:
    with open('./ai-2/gradientboosting-per_prediction_model.pkl', 'rb') as f:
        model = pickle.load(f)

    with open('./ai-2/gradientboosting-feature_cols.pkl', 'rb') as f:
        feature_cols = pickle.load(f)

    print(f"✓ 모델 로드 완료")
    print(f"✓ Feature 개수: {len(feature_cols)}개")
    print(f"✓ Features: {feature_cols}")
except FileNotFoundError as e:
    print(f"✗ 에러: 모델 파일을 찾을 수 없습니다.")
    print(f"  {e}")
    print("\n먼저 ./ai-2/ai-2-train-gradientboosting.py를 실행하여 모델을 학습하세요.")
    sys.exit(1)

print("\n[2/4] 예측용 데이터 로드 중...")
sys.stdout.flush()

try:
    df_predict = pd.read_csv('./ai-2/financial_data-predict.csv')
    print(f"✓ 예측 데이터 로드 완료: {df_predict.shape}")
    print(f"✓ 예측할 기업 수: {len(df_predict)}개")
    print(f"✓ 기업 목록: {', '.join(df_predict['company_name'].tolist())}")
except FileNotFoundError:
    print("✗ 에러: ./ai-2/financial_data-predict.csv 파일을 찾을 수 없습니다.")
    print("  샘플 데이터를 생성하여 사용합니다.")

    sample_data = {
        'company_name': ['삼성전자', 'SK하이닉스', 'LG전자'],
        'year': [2025, 2025, 2025],
        'quarter': ['Q3', 'Q3', 'Q3'],
        'total_assets': [500000000000000, 250000000000000, 150000000000000],
        'debt_ratio': [85.5, 72.3, 95.8],
        'operating_income': [50000000000, 25000000000, 15000000000],
        'roe': [12.5, 15.3, 8.7],
        'revenue_growth': [5.2, 8.1, -2.3],
        'total_sentiment_score': [8.5, 7.2, 6.8]
    }

    df_predict = pd.DataFrame(sample_data)
    print(f"✓ 샘플 데이터 생성 완료")
    print(f"✓ 예측할 기업 수: {len(df_predict)}개")
    print(f"✓ 기업 목록: {', '.join(df_predict['company_name'].tolist())}")

print("\n[3/4] 데이터 전처리 및 예측 중...")
sys.stdout.flush()

try:
    X_predict = df_predict[feature_cols].values
    print(f"✓ Feature 추출 완료: {X_predict.shape}")
except KeyError as e:
    print(f"✗ 에러: 필요한 컬럼이 데이터에 없습니다.")
    print(f"  누락된 컬럼: {e}")
    print(f"  필요한 컬럼: {feature_cols}")
    sys.exit(1)

if pd.DataFrame(X_predict).isnull().any().any():
    print("⚠ 경고: 데이터에 결측치가 있습니다. 예측 결과가 부정확할 수 있습니다.")

y_pred = model.predict(X_predict)

print("✓ 예측 완료!")

print("\n[4/4] 예측 결과")
print("="*80)

results = pd.DataFrame({
    'company_name': df_predict['company_name'],
    'year': df_predict['year'],
    'quarter': df_predict['quarter'],
    'predicted_per': y_pred,
    'total_assets': df_predict['total_assets'],
    'debt_ratio': df_predict['debt_ratio'],
    'operating_income': df_predict['operating_income'],
    'roe': df_predict['roe'],
    'revenue_growth': df_predict['revenue_growth'],
    'total_sentiment_score': df_predict['total_sentiment_score']
})

print("\n=== 2025년 Q3 PER 예측 결과 (GradientBoosting) ===")
print("(2025 Q2 데이터를 기반으로 2025 Q3 예측)")
print("-"*80)
print(f"{'기업명':<15} {'현재 분기':<12} {'예측 분기':<12} {'예측 PER':>10}")
print("-"*80)
for idx, row in results.iterrows():
    print(f"{row['company_name']:<15} {row['year']} {row['quarter']:<8} 2025 Q3       {row['predicted_per']:>10.2f}")

print("\n=== 상세 예측 정보 ===")
print("-"*80)
for idx, row in results.iterrows():
    print(f"\n[{row['company_name']}]")
    print(f"  2025 Q2 데이터:")
    print(f"    - 총자산: {row['total_assets']:,.0f}")
    print(f"    - 부채비율: {row['debt_ratio']:.1f}%")
    print(f"    - 영업이익: {row['operating_income']:,.0f}")
    print(f"    - ROE: {row['roe']:.1f}%")
    print(f"    - 매출성장률: {row['revenue_growth']:.1f}%")
    print(f"    - 감성점수: {row['total_sentiment_score']:.1f}")
    print(f"  → 2025 Q3 예측 PER: {row['predicted_per']:.2f}")

output_file = './ai-2/prediction_result-gradientboosting.csv'
results.to_csv(output_file, index=False, encoding='utf-8-sig')
print("\n" + "="*80)
print(f"✓ 결과 저장 완료: {output_file}")
print("="*80)
#!/usr/bin/env python3
"""
DART 재무정보 기반 다음 분기 예측 모델 학습 스크립트
XGBoost를 사용하여 직전 분기 데이터로 다음 분기 데이터를 예측
"""

import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import joblib
import warnings
warnings.filterwarnings('ignore')

def prepare_data(df):
    """
    데이터 전처리 및 분기별 시계열 데이터 준비
    """
    # 데이터 복사 및 정렬
    df = df.copy()
    df = df.sort_values(['corp_code', 'year', 'quarter'])

    # 분기를 숫자로 변환 (Q1=1, Q2=2, Q3=3, Q4=4 또는 이미 숫자인 경우 처리)
    if df['quarter'].dtype == 'object':
        df['quarter_num'] = df['quarter'].str.replace('Q', '').astype(int)
    else:
        df['quarter_num'] = df['quarter'].astype(int)

    # 연도와 분기를 합친 시간 인덱스 생성
    df['time_index'] = df['year'] * 10 + df['quarter_num']

    # 수치형 컬럼 선택 (예측에 사용할 특징)
    numeric_cols = ['total_assets', 'total_liabilities', 'total_equity',
                   'revenue', 'revenue_prev', 'operating_income',
                   'operating_income_prev', 'net_income', 'net_income_prev',
                   'revenue_growth', 'operating_margin', 'roe', 'debt_ratio']

    # 결측치 처리
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # 회사별로 다음 분기 데이터를 타겟으로 설정
    X_list = []
    y_list = []

    for corp in df['corp_code'].unique():
        corp_df = df[df['corp_code'] == corp].sort_values('time_index')

        if len(corp_df) < 2:
            continue

        for i in range(len(corp_df) - 1):
            # 현재 분기 데이터 (특징)
            current = corp_df.iloc[i]
            # 다음 분기 데이터 (타겟)
            next_quarter = corp_df.iloc[i + 1]

            # 특징 벡터 생성
            features = []
            for col in numeric_cols:
                if col in current.index:
                    val = current[col]
                    features.append(val if pd.notna(val) else 0)
                else:
                    features.append(0)

            # 시간 정보 추가
            features.append(current['year'])
            features.append(current['quarter_num'])

            # 타겟 벡터 생성 (다음 분기의 주요 지표들)
            targets = []
            target_cols = ['total_assets', 'total_liabilities', 'total_equity',
                          'revenue', 'operating_income', 'net_income',
                          'revenue_growth', 'operating_margin', 'roe', 'debt_ratio']

            for col in target_cols:
                if col in next_quarter.index:
                    val = next_quarter[col]
                    targets.append(val if pd.notna(val) else 0)
                else:
                    targets.append(0)

            X_list.append(features)
            y_list.append(targets)

    # 특징 이름 생성
    feature_names = numeric_cols + ['year', 'quarter_num']

    return np.array(X_list), np.array(y_list), feature_names, target_cols

def train_model(X, y, target_cols):
    """
    XGBoost 모델 학습
    각 타겟 변수에 대해 개별 모델 학습
    """
    # 데이터 분할 (80% 학습, 20% 테스트)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    models = {}
    results = {}

    print("모델 학습 시작...")
    print(f"학습 데이터: {X_train.shape[0]}개, 테스트 데이터: {X_test.shape[0]}개")
    print("-" * 50)

    # 각 타겟 변수에 대해 개별 모델 학습
    for idx, target_name in enumerate(target_cols):
        print(f"\n{target_name} 모델 학습 중...")

        # 타겟 데이터 추출
        y_train_target = y_train[:, idx]
        y_test_target = y_test[:, idx]

        # 0이 아닌 값이 있는 경우만 학습
        if np.any(y_train_target != 0):
            # XGBoost 모델 생성 및 학습
            model = XGBRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                n_jobs=-1
            )

            model.fit(X_train, y_train_target)

            # 예측
            y_pred = model.predict(X_test)

            # 평가 지표 계산
            mse = mean_squared_error(y_test_target, y_pred)
            mae = mean_absolute_error(y_test_target, y_pred)

            # R2 스코어 계산 (0이 아닌 값이 있는 경우만)
            non_zero_mask = y_test_target != 0
            if np.any(non_zero_mask):
                r2 = r2_score(y_test_target[non_zero_mask], y_pred[non_zero_mask])
            else:
                r2 = 0

            models[target_name] = model
            results[target_name] = {
                'mse': mse,
                'mae': mae,
                'r2': r2,
                'rmse': np.sqrt(mse)
            }

            print(f"  - RMSE: {np.sqrt(mse):,.0f}")
            print(f"  - MAE: {mae:,.0f}")
            print(f"  - R²: {r2:.4f}")

    return models, results

def main():
    """
    메인 실행 함수
    """
    print("=" * 50)
    print("DART 재무정보 기반 다음 분기 예측 모델 학습")
    print("=" * 50)

    # 데이터 로드
    print("\n데이터 로드 중...")
    df = pd.read_csv('financial_data_20250926_234152.csv')
    print(f"로드된 데이터: {len(df)}개 행")
    print(f"기업 수: {df['company_name'].nunique()}개")
    print(f"분기별 데이터: {df.groupby('corp_code').size().max()}개")

    # 데이터 준비
    print("\n데이터 전처리 중...")
    X, y, feature_names, target_cols = prepare_data(df)
    print(f"생성된 학습 데이터: {X.shape[0]}개 샘플, {X.shape[1]}개 특징")
    print(f"예측 대상: {len(target_cols)}개 변수")

    # 모델 학습
    models, results = train_model(X, y, target_cols)

    # 모델 저장
    print("\n" + "=" * 50)
    print("모델 저장 중...")

    model_data = {
        'models': models,
        'feature_names': feature_names,
        'target_cols': target_cols,
        'results': results
    }

    model_filename = 'financial_predict_model-20250926.pkl'
    joblib.dump(model_data, model_filename)
    print(f"모델이 '{model_filename}'로 저장되었습니다.")

    # 전체 성능 요약
    print("\n" + "=" * 50)
    print("전체 모델 성능 요약:")
    print("-" * 50)

    avg_r2 = np.mean([r['r2'] for r in results.values()])
    avg_rmse = np.mean([r['rmse'] for r in results.values()])
    avg_mae = np.mean([r['mae'] for r in results.values()])

    print(f"평균 R² 스코어: {avg_r2:.4f}")
    print(f"평균 RMSE: {avg_rmse:,.0f}")
    print(f"평균 MAE: {avg_mae:,.0f}")

    print("\n개별 모델 성능:")
    for target_name, metrics in results.items():
        print(f"\n{target_name}:")
        print(f"  - R² 스코어: {metrics['r2']:.4f}")
        print(f"  - RMSE: {metrics['rmse']:,.0f}")

    print("\n" + "=" * 50)
    print("모델 학습 및 저장 완료!")
    print("=" * 50)

    # 사용 예시
    print("\n사용 예시:")
    print("```python")
    print("import joblib")
    print("import pandas as pd")
    print("")
    print("# 모델 로드")
    print("model_data = joblib.load('financial_predict_model-20250926.pkl')")
    print("models = model_data['models']")
    print("feature_names = model_data['feature_names']")
    print("target_cols = model_data['target_cols']")
    print("")
    print("# 입력 데이터 준비 (CSV 파일 또는 DataFrame)")
    print("# input_df = pd.read_csv('input_data.csv')")
    print("# 특징 벡터 생성 후 예측")
    print("# predictions = {}")
    print("# for target_name, model in models.items():")
    print("#     predictions[target_name] = model.predict(X_input)")
    print("```")

if __name__ == "__main__":
    main()
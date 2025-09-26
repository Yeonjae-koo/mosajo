#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''
이 코드는 재무 데이터를 예측하는 XGBoost 모델 생성 코드입니다.
전 분기 데이터를 이용하여 다음 분기의 재무 정보를 예측하는 모델을 생성합니다.
'''

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.multioutput import MultiOutputRegressor
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import xgboost as xgb
import joblib
import warnings
warnings.filterwarnings('ignore')


def load_and_prepare_data(filepath):
    """CSV 파일 로드 및 데이터 준비"""
    print("데이터 로딩 중...")
    df = pd.read_csv(filepath)

    print(f"데이터 shape: {df.shape}")
    print(f"종목 수: {df['stock_code'].nunique()}")
    print(f"컬럼 수: {len(df.columns)}")

    # 시계열 순서로 정렬
    df = df.sort_values(['stock_code', 'bsns_year', 'quarter_label'])

    # 빈 문자열을 NaN으로 변환
    df = df.replace('', np.nan)

    # 숫자형 컬럼만 선택 (stock_code, bsns_year, quarter_label 제외)
    feature_columns = [col for col in df.columns
                      if col not in ['stock_code', 'bsns_year', 'quarter_label']]

    # feature 컬럼들을 숫자형으로 변환
    for col in feature_columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    print(f"예측 대상 feature 수: {len(feature_columns)}")

    return df, feature_columns


def create_time_series_pairs(df, feature_columns):
    """시계열 데이터에서 X(현재 분기), y(다음 분기) 쌍 생성"""
    print("\n시계열 쌍 생성 중...")
    X_list = []
    y_list = []

    # 각 종목별로 처리
    for stock_code in df['stock_code'].unique():
        stock_df = df[df['stock_code'] == stock_code].reset_index(drop=True)

        # 연속된 분기 쌍 생성
        for i in range(len(stock_df) - 1):
            current_quarter = stock_df.iloc[i]
            next_quarter = stock_df.iloc[i + 1]

            # 연도와 분기 확인하여 연속된 분기인지 검증
            current_year = current_quarter['bsns_year']
            current_q = current_quarter['quarter_label']
            next_year = next_quarter['bsns_year']
            next_q = next_quarter['quarter_label']

            # 연속된 분기인지 확인
            is_consecutive = False
            if current_year == next_year:
                if (current_q == 'Q1' and next_q == 'Q2') or \
                   (current_q == 'Q2' and next_q == 'Q3') or \
                   (current_q == 'Q3' and next_q == 'Q4'):
                    is_consecutive = True
            elif current_year == next_year - 1:
                if current_q == 'Q4' and next_q == 'Q1':
                    is_consecutive = True

            if is_consecutive:
                X_features = current_quarter[feature_columns].values
                y_features = next_quarter[feature_columns].values

                # NaN 처리 (0으로 대체)
                X_features = np.nan_to_num(X_features, nan=0.0)
                y_features = np.nan_to_num(y_features, nan=0.0)

                X_list.append(X_features)
                y_list.append(y_features)

    X = np.array(X_list)
    y = np.array(y_list)

    print(f"생성된 시계열 쌍 수: {len(X)}")
    print(f"X shape: {X.shape}, y shape: {y.shape}")

    return X, y


def train_xgboost_model(X_train, y_train, X_test, y_test, feature_columns):
    """XGBoost 모델 학습"""
    print("\nXGBoost 모델 학습 중...")

    # 데이터 정규화
    scaler_X = StandardScaler()
    scaler_y = StandardScaler()

    # NaN 및 Inf 값 처리
    X_train = np.nan_to_num(X_train, nan=0.0, posinf=0.0, neginf=0.0)
    X_test = np.nan_to_num(X_test, nan=0.0, posinf=0.0, neginf=0.0)
    y_train = np.nan_to_num(y_train, nan=0.0, posinf=0.0, neginf=0.0)
    y_test = np.nan_to_num(y_test, nan=0.0, posinf=0.0, neginf=0.0)

    X_train_scaled = scaler_X.fit_transform(X_train)
    X_test_scaled = scaler_X.transform(X_test)
    y_train_scaled = scaler_y.fit_transform(y_train)
    y_test_scaled = scaler_y.transform(y_test)

    # 다시 한번 NaN 처리 (스케일러 이후)
    X_train_scaled = np.nan_to_num(X_train_scaled, nan=0.0, posinf=0.0, neginf=0.0)
    X_test_scaled = np.nan_to_num(X_test_scaled, nan=0.0, posinf=0.0, neginf=0.0)
    y_train_scaled = np.nan_to_num(y_train_scaled, nan=0.0, posinf=0.0, neginf=0.0)
    y_test_scaled = np.nan_to_num(y_test_scaled, nan=0.0, posinf=0.0, neginf=0.0)

    # XGBoost 파라미터 설정
    xgb_params = {
        'n_estimators': 100,
        'max_depth': 6,
        'learning_rate': 0.1,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
        'random_state': 42,
        'n_jobs': -1
    }

    # MultiOutputRegressor로 다중 출력 처리
    base_model = xgb.XGBRegressor(**xgb_params)
    model = MultiOutputRegressor(base_model)

    # 모델 학습
    print("모델 훈련 시작...")
    model.fit(X_train_scaled, y_train_scaled)

    # 예측
    y_pred_scaled = model.predict(X_test_scaled)
    y_pred = scaler_y.inverse_transform(y_pred_scaled)

    # 성능 평가 - NaN 처리
    print("\n모델 성능 평가:")

    # 평가 전 완전한 NaN 처리 - float로 변환 후 처리
    y_test_float = np.array(y_test, dtype=np.float64)
    y_pred_float = np.array(y_pred, dtype=np.float64)

    y_test_clean = np.nan_to_num(y_test_float, nan=0.0, posinf=0.0, neginf=0.0)
    y_pred_clean = np.nan_to_num(y_pred_float, nan=0.0, posinf=0.0, neginf=0.0)

    mse = mean_squared_error(y_test_clean, y_pred_clean, multioutput='raw_values')
    mae = mean_absolute_error(y_test_clean, y_pred_clean, multioutput='raw_values')
    r2 = r2_score(y_test_clean, y_pred_clean, multioutput='raw_values')

    # 주요 지표들의 성능 출력
    important_features = ['ROE', '부채비율', '영업이익증가율(YoY)', '매출액증가율(YoY)', '순이익률']

    print("\n주요 재무지표 예측 성능:")
    for feature in important_features:
        if feature in feature_columns:
            idx = feature_columns.index(feature)
            print(f"{feature:20s} - MAE: {mae[idx]:8.3f}, MSE: {mse[idx]:10.3f}, R2: {r2[idx]:6.3f}")

    # 전체 평균 성능
    print(f"\n전체 평균 성능:")
    print(f"  평균 MAE: {np.mean(mae):.3f}")
    print(f"  평균 MSE: {np.mean(mse):.3f}")
    print(f"  평균 R2:  {np.mean(r2):.3f}")

    return model, scaler_X, scaler_y


def save_model(model, scaler_X, scaler_y, feature_columns, output_path):
    """모델과 관련 정보 저장"""
    print(f"\n모델 저장 중: {output_path}")

    model_package = {
        'model': model,
        'scaler_X': scaler_X,
        'scaler_y': scaler_y,
        'feature_columns': feature_columns,
        'model_info': {
            'description': '재무 데이터 다음 분기 예측 XGBoost 모델',
            'input': '현재 분기 재무 지표 (55개)',
            'output': '다음 분기 재무 지표 (55개)',
            'training_date': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    }

    joblib.dump(model_package, output_path)
    print(f"모델이 성공적으로 저장되었습니다: {output_path}")

    # 사용법 안내
    print("=" * 50)
    print("모델 사용 방법:")
    print("=" * 50)
    print("1. 모델 로드:")
    print("   model_package = joblib.load('sample-financial_predict_model.pkl')")
    print("\n2. 예측 수행:")
    print("   X_input = pd.read_csv('input.csv')  # 1행의 현재 분기 데이터")
    print("   X_scaled = model_package['scaler_X'].transform(X_input)")
    print("   y_pred_scaled = model_package['model'].predict(X_scaled)")
    print("   y_pred = model_package['scaler_y'].inverse_transform(y_pred_scaled)")
    print("\n3. 결과 저장:")
    print("   result_df = pd.DataFrame(y_pred, columns=model_package['feature_columns'])")
    print("   result_df.to_csv('output.csv', index=False)")


def main():
    """메인 실행 함수"""
    print("=" * 50)
    print("재무 데이터 예측 모델 생성")
    print("=" * 50)

    # 데이터 로드
    data_path = '/Users/baejaemyeong/Desktop/coding/mosajo/merged-sample-dart_indicators_wide.csv'
    df, feature_columns = load_and_prepare_data(data_path)

    # 시계열 쌍 생성
    X, y = create_time_series_pairs(df, feature_columns)

    # 학습/테스트 분할 (80:20)
    print("\n데이터 분할 (80:20)...")
    train_size = int(len(X) * 0.8)
    X_train, X_test = X[:train_size], X[train_size:]
    y_train, y_test = y[:train_size], y[train_size:]

    print(f"학습 데이터: {len(X_train)}개")
    print(f"테스트 데이터: {len(X_test)}개")

    # 모델 학습
    model, scaler_X, scaler_y = train_xgboost_model(
        X_train, y_train, X_test, y_test, feature_columns
    )

    # 모델 저장
    output_path = '/Users/baejaemyeong/Desktop/coding/mosajo/sample-financial_predict_model.pkl'
    save_model(model, scaler_X, scaler_y, feature_columns, output_path)

    print("\n모델 생성이 완료되었습니다!")


if __name__ == "__main__":
    main()
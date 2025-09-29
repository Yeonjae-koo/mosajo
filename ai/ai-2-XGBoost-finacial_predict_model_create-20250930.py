import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, mean_absolute_percentage_error
import xgboost as xgb
import joblib
import warnings
warnings.filterwarnings('ignore')

def prepare_data(df):
    """
    데이터를 전처리하고 다음 분기 예측을 위한 형태로 변환
    """
    df = df.copy()

    df = df.sort_values(['company_name', 'year', 'quarter'])

    feature_cols = [col for col in df.columns
                   if col not in ['market_capitalization', 'company_name', 'year', 'quarter', 'collected_at', 'corp_code']]

    X_list = []
    y_list = []
    company_list = []
    time_list = []

    for company in df['company_name'].unique():
        company_data = df[df['company_name'] == company].reset_index(drop=True)

        for i in range(len(company_data) - 1):
            X_list.append(company_data.loc[i, feature_cols].values)

            y_list.append(company_data.loc[i + 1, 'market_capitalization'])

            company_list.append(company)
            time_list.append((company_data.loc[i, 'year'], company_data.loc[i, 'quarter']))

    X = np.array(X_list)
    y = np.array(y_list)

    return X, y, feature_cols, company_list, time_list

def train_model():
    """
    XGBoost 모델 학습 및 평가
    """
    print("데이터 로딩 중...")
    df = pd.read_csv('./data/edit-final-financial_data_20250929.csv')

    print(f"데이터 shape: {df.shape}")
    print(f"회사 수: {df['company_name'].nunique()}")

    print("\n데이터 전처리 중...")
    X, y, feature_cols, company_list, time_list = prepare_data(df)

    print(f"학습 데이터 생성 완료: X shape={X.shape}, y shape={y.shape}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, shuffle=True
    )

    print(f"Train set: {X_train.shape}, Test set: {X_test.shape}")

    print("\nFeature 스케일링 중...")
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    print("\nXGBoost 모델 학습 중...")
    model = xgb.XGBRegressor(
        n_estimators=300,
        max_depth=8,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        objective='reg:squarederror',
        eval_metric='rmse',
        early_stopping_rounds=20,
        verbose=False
    )

    eval_set = [(X_test_scaled, y_test)]
    model.fit(
        X_train_scaled, y_train,
        eval_set=eval_set,
        verbose=False
    )

    print("모델 학습 완료!")

    print("\n모델 예측 중...")
    y_train_pred = model.predict(X_train_scaled)
    y_test_pred = model.predict(X_test_scaled)

    train_mse = mean_squared_error(y_train, y_train_pred)
    train_rmse = np.sqrt(train_mse)
    train_mae = mean_absolute_error(y_train, y_train_pred)
    train_r2 = r2_score(y_train, y_train_pred)
    train_mape = mean_absolute_percentage_error(y_train, y_train_pred)

    test_mse = mean_squared_error(y_test, y_test_pred)
    test_rmse = np.sqrt(test_mse)
    test_mae = mean_absolute_error(y_test, y_test_pred)
    test_r2 = r2_score(y_test, y_test_pred)
    test_mape = mean_absolute_percentage_error(y_test, y_test_pred)

    print("\n모델 저장 중...")
    model_data = {
        'model': model,
        'scaler': scaler,
        'feature_cols': feature_cols
    }
    joblib.dump(model_data, 'XGBoost-financial_predict_model-20250930.pkl')
    print("모델이 'XGBoost-financial_predict_model-20250930.pkl'로 저장되었습니다.")

    print("\n" + "="*60)
    print("모델 성능 지표")
    print("="*60)

    print("\n[Training Set Performance]")
    print(f"MSE:  {train_mse:,.0f}")
    print(f"RMSE: {train_rmse:,.0f}")
    print(f"MAE:  {train_mae:,.0f}")
    print(f"R2 Score: {train_r2:.4f}")
    print(f"MAPE: {train_mape:.2%}")

    print("\n[Test Set Performance]")
    print(f"MSE:  {test_mse:,.0f}")
    print(f"RMSE: {test_rmse:,.0f}")
    print(f"MAE:  {test_mae:,.0f}")
    print(f"R2 Score: {test_r2:.4f}")
    print(f"MAPE: {test_mape:.2%}")

    print("\n[Feature Importance Top 10]")
    feature_importance = pd.DataFrame({
        'feature': feature_cols,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)

    for idx, row in feature_importance.head(10).iterrows():
        print(f"{row['feature']}: {row['importance']:.4f}")

    print("\n[예측 예시 (Test set 첫 5개)]")
    for i in range(min(5, len(y_test))):
        print(f"실제값: {y_test[i]:,.0f} | 예측값: {y_test_pred[i]:,.0f} | 오차: {abs(y_test[i] - y_test_pred[i]):,.0f}")

if __name__ == "__main__":
    train_model()
import joblib
import pandas as pd
import numpy as np
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

model_path = 'sample-financial_predict_model.pkl'
test_data_path = 'sample_test_2025Q2_207940.csv'
output_path = 'sample_result_2025Q3_207940.csv'

print(f"모델 파일 로드 중: {model_path}")
loaded_data = joblib.load(model_path)
if isinstance(loaded_data, dict) and 'model' in loaded_data:
    model = loaded_data['model']
    print("모델을 딕셔너리에서 추출")
else:
    model = loaded_data
print("모델 로드 완료")
print(f"모델 타입: {type(model)}")

print(f"테스트 데이터 로드 중: {test_data_path}")
test_data = pd.read_csv(test_data_path)
print(f"테스트 데이터 shape: {test_data.shape}")
print(f"테스트 데이터 컬럼 수: {len(test_data.columns)}")

stock_code = test_data['stock_code'].values[0]
bsns_year = test_data['bsns_year'].values[0]
current_quarter = test_data['quarter_label'].values[0]

if current_quarter == 'Q2':
    next_quarter = 'Q3'
elif current_quarter == 'Q3':
    next_quarter = 'Q4'
elif current_quarter == 'Q4':
    next_quarter = 'Q1'
    bsns_year += 1
else:
    next_quarter = 'Q2'

print(f"현재 분기: {bsns_year} {current_quarter}")
print(f"예측 분기: {bsns_year} {next_quarter}")

features = test_data.drop(['stock_code', 'bsns_year', 'quarter_label'], axis=1)
print(f"입력 features shape: {features.shape}")

feature_columns = features.columns.tolist()

features_array = features.values
print(f"예측 시작...")
predictions = model.predict(features_array)
print(f"예측 완료. 예측값 shape: {predictions.shape}")

result_df = pd.DataFrame({
    'stock_code': [stock_code],
    'bsns_year': [bsns_year],
    'quarter_label': [next_quarter]
})

for i, col in enumerate(feature_columns):
    result_df[col] = predictions[0][i] if len(predictions.shape) > 1 else predictions[i]

print(f"결과 저장 중: {output_path}")
result_df.to_csv(output_path, index=False)
print(f"저장 완료!")

print("\n예측 결과 요약:")
print(f"- 종목 코드: {stock_code}")
print(f"- 예측 분기: {bsns_year} {next_quarter}")
print(f"- 예측된 지표 수: {len(feature_columns)}")
print(f"- 결과 파일: {output_path}")
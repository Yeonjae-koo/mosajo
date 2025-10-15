# 모델 하이퍼파라미터 설정 가이드

## 1. LSTM 모델
**파일:** `ai-1-train-LSTM.py`

### 모델 아키텍처 (125-134행)
| 파라미터 | 설정값 | 설명 |
|---------|--------|------|
| LSTM Layer 1 | `128` | 첫 번째 LSTM 레이어 유닛 수 |
| LSTM Layer 2 | `64` | 두 번째 LSTM 레이어 유닛 수 |
| LSTM Layer 3 | `32` | 세 번째 LSTM 레이어 유닛 수 |
| Dense Layer | `16` | Dense 레이어 유닛 수 |
| Dropout | `0.2` | 드롭아웃 비율 (20%) |

### 컴파일 설정 (136-140행)
| 파라미터 | 설정값 | 설명 |
|---------|--------|------|
| `learning_rate` | `0.001` | Adam optimizer 학습률 |
| `loss` | `'mse'` | 손실 함수 (Mean Squared Error) |
| `metrics` | `['mae']` | 평가 지표 (Mean Absolute Error) |

### Early Stopping (147-152행)
| 파라미터 | 설정값 | 설명 |
|---------|--------|------|
| `patience` | `20` | 개선 없을 때 대기 epoch 수 |
| `monitor` | `'val_loss'` | 모니터링 지표 |
| `restore_best_weights` | `True` | 최적 가중치 복원 여부 |

### Learning Rate 감소 (154-160행)
| 파라미터 | 설정값 | 설명 |
|---------|--------|------|
| `factor` | `0.5` | 학습률 감소 비율 |
| `patience` | `10` | 학습률 감소 전 대기 epoch 수 |
| `min_lr` | `1e-7` | 최소 학습률 |

### 학습 설정 (167-174행)
| 파라미터 | 설정값 | 설명 |
|---------|--------|------|
| `epochs` | `200` | 최대 epoch 수 |
| `batch_size` | `32` | **배치 사이즈** |
| `validation_split` | `0.2` | Validation 데이터 비율 (20%) |

---

## 2. XGBoost 모델
**파일:** `ai-1-train-XGBoost.py`

### 모델 파라미터 (98-112행)
| 파라미터 | 설정값 | 설명 |
|---------|--------|------|
| `n_estimators` | `500` | 최대 트리 개수 |
| `learning_rate` | `0.05` | 학습률 |
| `max_depth` | `7` | 트리 최대 깊이 |
| `min_child_weight` | `3` | 자식 노드 최소 가중치 |
| `subsample` | `0.8` | 샘플링 비율 (80%) |
| `colsample_bytree` | `0.8` | 특성 샘플링 비율 (80%) |
| `gamma` | `0.1` | 분할 최소 손실 감소 |
| `reg_alpha` | `0.1` | L1 정규화 |
| `reg_lambda` | `1.0` | L2 정규화 |
| `early_stopping_rounds` | `50` | Early stopping 라운드 수 |
| `eval_metric` | `'mae'` | 평가 지표 |

### 학습 설정 (115-119행)
| 파라미터 | 설정값 | 설명 |
|---------|--------|------|
| `verbose` | `10` | 10 라운드마다 진행 상황 출력 |

---

## 3. GradientBoosting 모델
**파일:** `ai-1-train-GradientBoosting.py`

### 모델 파라미터 (99-112행)
| 파라미터 | 설정값 | 설명 |
|---------|--------|------|
| `n_estimators` | `500` | 최대 estimator 개수 |
| `learning_rate` | `0.05` | 학습률 |
| `max_depth` | `7` | 트리 최대 깊이 |
| `min_samples_split` | `5` | 분할 최소 샘플 수 |
| `min_samples_leaf` | `2` | 리프 최소 샘플 수 |
| `subsample` | `0.8` | 샘플링 비율 (80%) |
| `max_features` | `'sqrt'` | 특성 선택 방법 |
| `validation_fraction` | `0.2` | Validation 비율 (20%) |
| `n_iter_no_change` | `50` | Early stopping 반복 수 |
| `tol` | `1e-4` | 개선 임계값 |

---

## 최적화 가이드

### LSTM 모델 튜닝
```python
# 모델 구조 조정 (126, 128, 130행)
LSTM(128, ...) → LSTM(256, ...)  # 유닛 수 증가
Dropout(0.2) → Dropout(0.3)      # 드롭아웃 증가

# 학습 설정 조정 (137, 171행)
learning_rate=0.001 → learning_rate=0.0005  # 학습률 감소
batch_size=32 → batch_size=64               # 배치 사이즈 증가
```

### XGBoost & GradientBoosting 튜닝
| 파라미터 | 효과 | 권장 방향 |
|---------|------|----------|
| `learning_rate` | 학습 속도 | 낮을수록 느리지만 정확 (0.01~0.1) |
| `max_depth` | 과적합 방지 | 낮을수록 단순한 모델 (3~10) |
| `n_estimators` | 트리 개수 | 많을수록 느림 (100~1000) |
| 정규화 파라미터 | 과적합 방지 | `reg_alpha`, `reg_lambda`, `gamma` 증가 |

### 일반적인 최적화 순서
1. **Learning rate**: 0.1 → 0.05 → 0.01 순으로 테스트
2. **Max depth**: 5 → 7 → 10 순으로 테스트
3. **정규화**: 과적합 발생 시 강화
4. **Early stopping**: 학습 시간 단축 및 과적합 방지

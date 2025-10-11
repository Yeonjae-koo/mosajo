"""
기업별 기사-사업 내용 유사도 분석 결과에서 1시그마 이상 벗어나는 기사를 제거하는 스크립트

각 기업별로:
1. 유사도의 평균과 표준편차 계산
2. 평균 ± 1시그마 범위를 벗어나는 기사 제거
3. 필터링된 결과를 ./data/news/after에 저장
4. 중단되어도 이어서 진행 가능하도록 처리된 기업은 건너뛰기
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys

# 디렉토리 설정
INPUT_DIR = Path("./data/news/title")
OUTPUT_DIR = Path("./data/news/after")

# 출력 디렉토리 생성
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def get_similarity_column(df):
    """
    유사도 컬럼을 찾아서 반환
    가능한 컬럼명: business_similarity, similarity, cosine_similarity 등
    """
    possible_names = [
        'business_similarity',
        'similarity',
        'cosine_similarity',
        'business_sim',
        'sim_score'
    ]

    for col in df.columns:
        if any(name in col.lower() for name in possible_names):
            return col

    # 찾지 못한 경우 모든 컬럼 출력
    raise ValueError(f"유사도 컬럼을 찾을 수 없습니다. 사용 가능한 컬럼: {df.columns.tolist()}")

def filter_by_sigma(df, similarity_col, n_sigma=1):
    """
    평균 ± n_sigma 범위를 벗어나는 행 제거

    Args:
        df: 입력 데이터프레임
        similarity_col: 유사도 컬럼명
        n_sigma: 시그마 배수 (기본값: 1)

    Returns:
        필터링된 데이터프레임, 통계 정보
    """
    # 유사도 통계 계산
    mean_sim = df[similarity_col].mean()
    std_sim = df[similarity_col].std()

    # 범위 계산
    lower_bound = mean_sim - n_sigma * std_sim
    upper_bound = mean_sim + n_sigma * std_sim

    # 필터링
    filtered_df = df[
        (df[similarity_col] >= lower_bound) &
        (df[similarity_col] <= upper_bound)
    ].copy()

    stats = {
        'mean': mean_sim,
        'std': std_sim,
        'lower_bound': lower_bound,
        'upper_bound': upper_bound,
        'original_count': len(df),
        'filtered_count': len(filtered_df),
        'removed_count': len(df) - len(filtered_df),
        'removed_ratio': (len(df) - len(filtered_df)) / len(df) * 100
    }

    return filtered_df, stats

def process_company_file(input_path, output_path):
    """
    기업별 파일 처리

    Args:
        input_path: 입력 parquet 파일 경로
        output_path: 출력 parquet 파일 경로

    Returns:
        처리 성공 여부, 통계 정보
    """
    try:
        # 데이터 읽기
        df = pd.read_parquet(input_path)

        if len(df) == 0:
            print(f"  ⚠️  빈 파일입니다. 건너뜁니다.")
            return False, None

        # 유사도 컬럼 찾기
        similarity_col = get_similarity_column(df)

        # 필터링
        filtered_df, stats = filter_by_sigma(df, similarity_col, n_sigma=1)

        # 결과 저장
        filtered_df.to_parquet(output_path, index=False)

        return True, stats

    except Exception as e:
        print(f"  ❌ 오류 발생: {str(e)}")
        return False, None

def main():
    """메인 실행 함수"""

    # 입력 디렉토리의 모든 parquet 파일 찾기
    input_files = sorted(INPUT_DIR.glob("news_sentiment_analysis-*.parquet"))

    if not input_files:
        print("❌ 처리할 파일을 찾을 수 없습니다.")
        sys.exit(1)

    print(f"📊 총 {len(input_files)}개 기업 파일 발견\n")

    # 처리 통계
    total_processed = 0
    total_skipped = 0
    total_failed = 0
    all_stats = []

    # 각 파일 처리
    for idx, input_path in enumerate(input_files, 1):
        # 출력 파일명 생성 (동일한 파일명 유지)
        output_path = OUTPUT_DIR / input_path.name

        # 기업명 추출
        company_name = input_path.stem.replace("news_sentiment_analysis-", "")

        print(f"[{idx}/{len(input_files)}] {company_name}")

        # 이미 처리된 파일인지 확인
        if output_path.exists():
            print(f"  ✓ 이미 처리됨. 건너뜁니다.\n")
            total_skipped += 1
            continue

        # 파일 처리
        success, stats = process_company_file(input_path, output_path)

        if success and stats:
            total_processed += 1
            all_stats.append({'company': company_name, **stats})

            print(f"  ✓ 완료!")
            print(f"    - 평균: {stats['mean']:.4f}, 표준편차: {stats['std']:.4f}")
            print(f"    - 범위: [{stats['lower_bound']:.4f}, {stats['upper_bound']:.4f}]")
            print(f"    - 원본: {stats['original_count']:,}건 → 필터링 후: {stats['filtered_count']:,}건")
            print(f"    - 제거: {stats['removed_count']:,}건 ({stats['removed_ratio']:.2f}%)")
            print(f"    - 저장 위치: {output_path}\n")
        else:
            total_failed += 1

    # 최종 요약
    print("=" * 80)
    print("📊 처리 완료 요약")
    print("=" * 80)
    print(f"✓ 처리 완료: {total_processed}개")
    print(f"⊘ 건너뜀 (이미 처리됨): {total_skipped}개")
    print(f"✗ 실패: {total_failed}개")
    print(f"합계: {total_processed + total_skipped + total_failed}개")

    # 전체 통계
    if all_stats:
        print("\n" + "=" * 80)
        print("📈 전체 통계")
        print("=" * 80)

        total_original = sum(s['original_count'] for s in all_stats)
        total_filtered = sum(s['filtered_count'] for s in all_stats)
        total_removed = sum(s['removed_count'] for s in all_stats)

        print(f"전체 원본 기사 수: {total_original:,}건")
        print(f"전체 필터링 후 기사 수: {total_filtered:,}건")
        print(f"전체 제거된 기사 수: {total_removed:,}건 ({total_removed/total_original*100:.2f}%)")

        avg_removal_ratio = np.mean([s['removed_ratio'] for s in all_stats])
        print(f"평균 제거율: {avg_removal_ratio:.2f}%")

    print("\n✅ 모든 작업이 완료되었습니다!")

if __name__ == "__main__":
    main()
"""
뉴스 감성 분석 결과를 벡터 임베딩하여 Parquet 형식으로 저장하는 스크립트

입력: ./data/news/before/*.csv (기업별 뉴스 감성 분석 결과)
출력: ./data/news/title/*.parquet (임베딩 벡터가 포함된 Parquet 파일)

임베딩 모델: sbert-klue-kor-base
임베딩 대상: title + description (결합)
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List
from tqdm import tqdm

from langchain_huggingface import HuggingFaceEmbeddings


# 경로 설정
INPUT_DIR = Path("./data/news/before")
OUTPUT_DIR = Path("./data/news/title")
MODEL_NAME = "jhgan/ko-sbert-sts"  # sbert-klue-kor-base (현재)
# MODEL_NAME = "jhgan/ko-sroberta-multitask"  # 추후 사용 예정

# 출력 디렉토리 생성
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def initialize_embeddings() -> HuggingFaceEmbeddings:
    """임베딩 모델 초기화"""
    print(f"임베딩 모델 로딩 중: {MODEL_NAME}")
    embeddings = HuggingFaceEmbeddings(
        model_name=MODEL_NAME,
        model_kwargs={'device': 'cpu'},  # GPU 사용 시 'cuda'로 변경
        encode_kwargs={'normalize_embeddings': True}
    )
    print("모델 로딩 완료")
    return embeddings


def combine_text(row: pd.Series) -> str:
    """title과 description을 결합하여 하나의 텍스트로 반환"""
    title = str(row['title']) if pd.notna(row['title']) else ""
    description = str(row['description']) if pd.notna(row['description']) else ""

    # title과 description을 결합 (구분자로 공백 사용)
    combined = f"{title} {description}".strip()
    return combined


def process_csv_file(
    csv_path: Path,
    embeddings: HuggingFaceEmbeddings,
    batch_size: int = 32
) -> pd.DataFrame:
    """CSV 파일을 읽어서 임베딩을 생성하고 DataFrame 반환"""

    # CSV 파일 읽기
    print(f"  CSV 파일 읽기: {csv_path.name}")
    df = pd.read_csv(csv_path)

    # 원본 칼럼 확인
    expected_columns = ['title', 'description', 'published date', 'url', 'publisher', 'sentiment']
    for col in expected_columns:
        if col not in df.columns:
            raise ValueError(f"필수 칼럼 '{col}'이 CSV 파일에 없습니다: {csv_path.name}")

    # title과 description 결합
    print(f"  텍스트 결합 중... (총 {len(df)}개 뉴스)")
    combined_texts = df.apply(combine_text, axis=1).tolist()

    # 배치 단위로 임베딩 생성
    print(f"  임베딩 생성 중... (배치 크기: {batch_size})")
    all_embeddings = []

    for i in tqdm(range(0, len(combined_texts), batch_size), desc="  임베딩 진행"):
        batch = combined_texts[i:i + batch_size]
        batch_embeddings = embeddings.embed_documents(batch)
        all_embeddings.extend(batch_embeddings)

    # 임베딩을 DataFrame에 추가
    df['title_embedded'] = all_embeddings

    print(f"  임베딩 완료: {len(all_embeddings)}개 벡터 생성")
    return df


def get_processed_files(output_dir: Path) -> set:
    """이미 처리된 파일 목록 반환"""
    processed = set()
    if output_dir.exists():
        for parquet_file in output_dir.glob("*.parquet"):
            # .parquet 확장자를 .csv로 변경하여 원본 파일명 복원
            csv_filename = parquet_file.stem + ".csv"
            processed.add(csv_filename)
    return processed


def main():
    """메인 실행 함수"""
    print("=" * 80)
    print("뉴스 감성 분석 임베딩 생성 프로그램")
    print("=" * 80)

    # 임베딩 모델 초기화
    embeddings = initialize_embeddings()

    # 입력 CSV 파일 목록 가져오기
    csv_files = sorted(list(INPUT_DIR.glob("news_sentiment_analysis-*.csv")))
    print(f"\n총 {len(csv_files)}개의 CSV 파일 발견")

    # 이미 처리된 파일 확인
    processed_files = get_processed_files(OUTPUT_DIR)
    print(f"이미 처리된 파일: {len(processed_files)}개")

    # 처리할 파일 필터링
    files_to_process = [f for f in csv_files if f.name not in processed_files]
    print(f"처리할 파일: {len(files_to_process)}개")

    if not files_to_process:
        print("\n모든 파일이 이미 처리되었습니다!")
        return

    # 각 CSV 파일 처리
    print("\n" + "=" * 80)
    print("파일 처리 시작")
    print("=" * 80)

    for idx, csv_path in enumerate(files_to_process, 1):
        print(f"\n[{idx}/{len(files_to_process)}] 처리 중: {csv_path.name}")

        try:
            # CSV 파일 처리 및 임베딩 생성
            df_embedded = process_csv_file(csv_path, embeddings)

            # Parquet 파일로 저장
            output_filename = csv_path.stem + ".parquet"
            output_path = OUTPUT_DIR / output_filename

            print(f"  Parquet 파일 저장 중: {output_filename}")
            df_embedded.to_parquet(output_path, index=False, engine='pyarrow')

            print(f"  ✓ 완료: {output_filename}")
            print(f"    - 뉴스 개수: {len(df_embedded)}")
            print(f"    - 임베딩 차원: {len(df_embedded['title_embedded'].iloc[0])}")

        except Exception as e:
            print(f"  ✗ 오류 발생: {csv_path.name}")
            print(f"    에러 메시지: {str(e)}")
            print(f"    스킵하고 다음 파일로 이동합니다...")
            continue

    print("\n" + "=" * 80)
    print("모든 파일 처리 완료!")
    print("=" * 80)

    # 최종 통계
    final_parquet_files = list(OUTPUT_DIR.glob("*.parquet"))
    print(f"\n최종 생성된 Parquet 파일 개수: {len(final_parquet_files)}")


if __name__ == "__main__":
    main()

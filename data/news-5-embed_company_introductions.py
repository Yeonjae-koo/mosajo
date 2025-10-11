"""
회사 사업 내용 임베딩 스크립트

LangChain을 사용하여 회사별 사업 내용을 벡터 임베딩하고 parquet 파일로 저장합니다.
중간에 중단되어도 이어서 작업할 수 있도록 설계되었습니다.

임베딩 모델: sbert-klue-kor-base (추후 ko-sroberta-multitask 사용 예정)
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict
from tqdm import tqdm

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings


# ============== 설정 ==============
INPUT_CSV = "./data/news/introduce/company_introductions.csv"
OUTPUT_DIR = "./data/news/introduce"
OUTPUT_FILE = "company_introductions_embedded.parquet"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, OUTPUT_FILE)

# 임베딩 모델 설정
EMBEDDING_MODEL = "snunlp/KR-SBERT-V40K-klueNLI-augSTS"  # sbert-klue-kor-base
# EMBEDDING_MODEL = "ko-sroberta-multitask"  # 추후 사용 예정

# 청킹 설정
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# ============== 함수 정의 ==============

def load_existing_results(output_path: str) -> set:
    """
    이미 처리된 회사 목록을 로드합니다.

    Args:
        output_path: 결과 parquet 파일 경로

    Returns:
        처리된 회사명 집합
    """
    if os.path.exists(output_path):
        try:
            df = pd.read_parquet(output_path)
            processed_companies = set(df['company_name'].tolist())
            print(f"✓ 기존 결과 파일 발견: {len(processed_companies)}개 회사가 이미 처리되었습니다.")
            return processed_companies
        except Exception as e:
            print(f"⚠ 기존 결과 파일 로드 실패: {e}")
            return set()
    else:
        print("○ 기존 결과 파일이 없습니다. 처음부터 시작합니다.")
        return set()


def initialize_embeddings(model_name: str) -> HuggingFaceEmbeddings:
    """
    임베딩 모델을 초기화합니다.

    Args:
        model_name: HuggingFace 모델명

    Returns:
        HuggingFaceEmbeddings 객체
    """
    print(f"\n임베딩 모델 로딩 중: {model_name}")
    embeddings = HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={'device': 'cpu'},  # GPU 사용 시 'cuda'로 변경
        encode_kwargs={'normalize_embeddings': True}
    )
    print("✓ 임베딩 모델 로딩 완료\n")
    return embeddings


def create_text_splitter(chunk_size: int, chunk_overlap: int) -> RecursiveCharacterTextSplitter:
    """
    텍스트 분할기를 생성합니다.

    Args:
        chunk_size: 청크 크기
        chunk_overlap: 청크 간 중복 크기

    Returns:
        RecursiveCharacterTextSplitter 객체
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]
    )


def embed_text(
    text: str,
    embeddings: HuggingFaceEmbeddings,
    text_splitter: RecursiveCharacterTextSplitter
) -> np.ndarray:
    """
    텍스트를 청킹하고 임베딩한 후 평균 벡터를 반환합니다.

    Args:
        text: 임베딩할 텍스트
        embeddings: 임베딩 모델
        text_splitter: 텍스트 분할기

    Returns:
        평균 임베딩 벡터 (numpy array)
    """
    # 1. 텍스트 청킹
    chunks = text_splitter.split_text(text)

    # 2. 각 청크를 임베딩
    chunk_embeddings = []
    for chunk in chunks:
        try:
            chunk_embedding = embeddings.embed_query(chunk)
            chunk_embeddings.append(chunk_embedding)
        except Exception as e:
            print(f"    ⚠ 청크 임베딩 실패: {e}")
            continue

    # 3. 모든 청크 임베딩의 평균 계산
    if chunk_embeddings:
        avg_embedding = np.mean(chunk_embeddings, axis=0)
        return avg_embedding
    else:
        raise ValueError("임베딩할 청크가 없습니다.")


def save_result(company_name: str, embedding: np.ndarray, output_path: str):
    """
    단일 회사의 임베딩 결과를 parquet 파일에 추가 저장합니다.

    Args:
        company_name: 회사명
        embedding: 임베딩 벡터
        output_path: 출력 파일 경로
    """
    # 새로운 결과 DataFrame 생성
    new_row = pd.DataFrame({
        'company_name': [company_name],
        'introduce_embedded': [embedding.tolist()]
    })

    # 파일이 존재하면 append, 없으면 새로 생성
    if os.path.exists(output_path):
        existing_df = pd.read_parquet(output_path)
        updated_df = pd.concat([existing_df, new_row], ignore_index=True)
    else:
        updated_df = new_row

    # Parquet 저장
    updated_df.to_parquet(output_path, index=False)


def main():
    """메인 실행 함수"""

    print("=" * 60)
    print("회사 사업 내용 임베딩 프로세스 시작")
    print("=" * 60)

    # 0. 출력 디렉토리 확인
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. 입력 데이터 로드
    print(f"\n1. 입력 데이터 로드 중: {INPUT_CSV}")
    df = pd.read_csv(INPUT_CSV)
    print(f"   총 {len(df)}개 회사 데이터 로드 완료")

    # 2. 이미 처리된 회사 확인
    print("\n2. 이미 처리된 회사 확인 중...")
    processed_companies = load_existing_results(OUTPUT_PATH)

    # 3. 처리할 회사 필터링
    companies_to_process = df[~df['company_name'].isin(processed_companies)]
    print(f"\n3. 처리 대상: {len(companies_to_process)}개 회사")

    if len(companies_to_process) == 0:
        print("\n✓ 모든 회사가 이미 처리되었습니다. 종료합니다.")
        return

    # 4. 임베딩 모델 및 텍스트 분할기 초기화
    print("\n4. 모델 초기화 중...")
    embeddings = initialize_embeddings(EMBEDDING_MODEL)
    text_splitter = create_text_splitter(CHUNK_SIZE, CHUNK_OVERLAP)
    print(f"   청크 크기: {CHUNK_SIZE}, 청크 중복: {CHUNK_OVERLAP}")

    # 5. 각 회사별 임베딩 수행
    print("\n5. 임베딩 시작...")
    print("=" * 60)

    success_count = 0
    fail_count = 0

    for idx, row in tqdm(companies_to_process.iterrows(),
                         total=len(companies_to_process),
                         desc="임베딩 진행"):
        company_name = row['company_name']
        company_intro = row['company_introduce']

        try:
            # 5-1. 텍스트 임베딩
            embedding_vector = embed_text(company_intro, embeddings, text_splitter)

            # 5-2. 결과 저장
            save_result(company_name, embedding_vector, OUTPUT_PATH)

            success_count += 1
            print(f"  ✓ [{success_count}] {company_name} 완료 (벡터 차원: {len(embedding_vector)})")

        except Exception as e:
            fail_count += 1
            print(f"  ✗ [{fail_count}] {company_name} 실패: {e}")
            continue

    # 6. 최종 결과 출력
    print("\n" + "=" * 60)
    print("임베딩 프로세스 완료")
    print("=" * 60)
    print(f"성공: {success_count}개")
    print(f"실패: {fail_count}개")
    print(f"결과 파일: {OUTPUT_PATH}")

    # 7. 최종 결과 확인
    final_df = pd.read_parquet(OUTPUT_PATH)
    print(f"\n최종 저장된 회사 수: {len(final_df)}개")
    print(f"컬럼: {list(final_df.columns)}")
    print("\n처음 3개 회사:")
    print(final_df[['company_name']].head(3))


if __name__ == "__main__":
    main()

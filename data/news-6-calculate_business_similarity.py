"""
뉴스 임베딩과 회사 사업 내용 임베딩 간의 유사도 계산 스크립트

각 뉴스 기사의 임베딩과 해당 회사의 사업 내용 임베딩을 비교하여
코사인 유사도를 계산하고 parquet 파일에 새로운 컬럼으로 저장합니다.

입력:
  - ./data/news/title/*.parquet (기업별 뉴스 임베딩)
  - ./data/news/introduce/company_introductions_embedded.parquet (회사 사업 내용 임베딩)

출력:
  - ./data/news/title/*.parquet (business_similarity 컬럼 추가)

중간에 중단되어도 이어서 작업할 수 있도록 설계되었습니다.
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List
from tqdm import tqdm
from sklearn.metrics.pairwise import cosine_similarity


# ============== 설정 ==============
TITLE_DIR = Path("./data/news/title")
INTRODUCE_PATH = Path("./data/news/introduce/company_introductions_embedded.parquet")
SIMILARITY_COLUMN = "business_similarity"  # 추가할 컬럼명


# ============== 함수 정의 ==============

def load_company_embeddings(introduce_path: Path) -> Dict[str, np.ndarray]:
    """
    회사 사업 내용 임베딩을 로드하여 딕셔너리로 반환합니다.

    Args:
        introduce_path: 회사 소개 임베딩 파일 경로

    Returns:
        {회사명: 임베딩 벡터} 딕셔너리
    """
    print(f"\n회사 사업 내용 임베딩 로드 중: {introduce_path.name}")
    df = pd.read_parquet(introduce_path)

    company_embeddings = {}
    for _, row in df.iterrows():
        company_name = row['company_name']
        embedding = np.array(row['introduce_embedded'])
        company_embeddings[company_name] = embedding

    print(f"✓ {len(company_embeddings)}개 회사의 임베딩 로드 완료")
    return company_embeddings


def extract_company_name(filename: str) -> str:
    """
    파일명에서 회사명을 추출합니다.

    예: "news_sentiment_analysis-삼성전자.parquet" -> "삼성전자"

    Args:
        filename: 파일명

    Returns:
        회사명
    """
    # "news_sentiment_analysis-" 제거
    name = filename.replace("news_sentiment_analysis-", "")
    # ".parquet" 제거
    name = name.replace(".parquet", "")
    return name


def calculate_similarity(
    news_embedding: np.ndarray,
    company_embedding: np.ndarray
) -> float:
    """
    두 임베딩 벡터 간의 코사인 유사도를 계산합니다.

    Args:
        news_embedding: 뉴스 임베딩 벡터
        company_embedding: 회사 사업 내용 임베딩 벡터

    Returns:
        코사인 유사도 (0~1)
    """
    # numpy array로 변환 (리스트로 저장되어 있을 수 있음)
    if not isinstance(news_embedding, np.ndarray):
        news_embedding = np.array(news_embedding)
    if not isinstance(company_embedding, np.ndarray):
        company_embedding = np.array(company_embedding)

    # 2차원 배열로 reshape (cosine_similarity 요구사항)
    news_vec = news_embedding.reshape(1, -1)
    company_vec = company_embedding.reshape(1, -1)

    # 코사인 유사도 계산
    similarity = cosine_similarity(news_vec, company_vec)[0][0]
    return float(similarity)


def process_news_file(
    file_path: Path,
    company_embeddings: Dict[str, np.ndarray]
) -> bool:
    """
    단일 뉴스 파일을 처리하여 유사도를 계산하고 저장합니다.

    Args:
        file_path: 뉴스 parquet 파일 경로
        company_embeddings: {회사명: 임베딩} 딕셔너리

    Returns:
        성공 여부
    """
    # 1. 회사명 추출
    company_name = extract_company_name(file_path.name)

    # 2. 해당 회사의 사업 내용 임베딩 확인
    if company_name not in company_embeddings:
        print(f"  ⚠ '{company_name}' 회사의 사업 내용 임베딩이 없습니다. 스킵합니다.")
        return False

    company_embedding = company_embeddings[company_name]

    # 3. 뉴스 파일 로드
    print(f"  파일 로드 중: {file_path.name}")
    df = pd.read_parquet(file_path)

    # 4. 이미 유사도가 계산되어 있는지 확인
    if SIMILARITY_COLUMN in df.columns:
        print(f"  ○ 이미 '{SIMILARITY_COLUMN}' 컬럼이 존재합니다. 스킵합니다.")
        return True

    # 5. 각 뉴스별 유사도 계산
    print(f"  유사도 계산 중... (총 {len(df)}개 뉴스)")
    similarities = []

    for _, row in tqdm(df.iterrows(), total=len(df), desc="  진행", leave=False):
        news_embedding = row['title_embedded']
        similarity = calculate_similarity(news_embedding, company_embedding)
        similarities.append(similarity)

    # 6. 유사도 컬럼 추가
    df[SIMILARITY_COLUMN] = similarities

    # 7. 파일 저장
    print(f"  파일 저장 중: {file_path.name}")
    df.to_parquet(file_path, index=False, engine='pyarrow')

    # 8. 통계 출력
    print(f"  ✓ 완료: {company_name}")
    print(f"    - 뉴스 개수: {len(df)}")
    print(f"    - 유사도 평균: {np.mean(similarities):.4f}")
    print(f"    - 유사도 최소: {np.min(similarities):.4f}")
    print(f"    - 유사도 최대: {np.max(similarities):.4f}")

    return True


def get_news_files(title_dir: Path) -> List[Path]:
    """
    처리할 뉴스 파일 목록을 반환합니다.

    Args:
        title_dir: 뉴스 파일이 있는 디렉토리

    Returns:
        parquet 파일 경로 리스트
    """
    news_files = sorted(list(title_dir.glob("news_sentiment_analysis-*.parquet")))
    return news_files


def main():
    """메인 실행 함수"""

    print("=" * 80)
    print("뉴스-사업내용 유사도 계산 프로세스")
    print("=" * 80)

    # 1. 회사 사업 내용 임베딩 로드
    print("\n[1/4] 회사 사업 내용 임베딩 로드")
    if not INTRODUCE_PATH.exists():
        print(f"✗ 오류: 회사 소개 임베딩 파일이 없습니다: {INTRODUCE_PATH}")
        return

    company_embeddings = load_company_embeddings(INTRODUCE_PATH)

    # 2. 뉴스 파일 목록 가져오기
    print("\n[2/4] 뉴스 파일 목록 가져오기")
    news_files = get_news_files(TITLE_DIR)
    print(f"✓ 총 {len(news_files)}개 파일 발견")

    if not news_files:
        print("✗ 처리할 뉴스 파일이 없습니다.")
        return

    # 3. 각 파일 처리
    print("\n[3/4] 각 파일별 유사도 계산 및 저장")
    print("=" * 80)

    success_count = 0
    skip_count = 0
    fail_count = 0

    for idx, file_path in enumerate(news_files, 1):
        print(f"\n[{idx}/{len(news_files)}] 처리 중: {file_path.name}")

        try:
            result = process_news_file(file_path, company_embeddings)
            if result:
                # 파일이 이미 처리되었는지 확인
                df = pd.read_parquet(file_path)
                if SIMILARITY_COLUMN in df.columns:
                    # 방금 처리했는지, 이전에 처리했는지 확인
                    if idx == 1 or file_path.name != news_files[idx-2].name:
                        # 새로 처리한 경우
                        success_count += 1
                    else:
                        # 이미 처리되어 있던 경우
                        skip_count += 1
                else:
                    success_count += 1
            else:
                skip_count += 1

        except Exception as e:
            fail_count += 1
            print(f"  ✗ 오류 발생: {file_path.name}")
            print(f"    에러 메시지: {str(e)}")
            print(f"    다음 파일로 이동합니다...")
            continue

    # 4. 최종 결과
    print("\n" + "=" * 80)
    print("[4/4] 처리 완료")
    print("=" * 80)
    print(f"성공: {success_count}개")
    print(f"스킵: {skip_count}개 (이미 처리됨 또는 회사 정보 없음)")
    print(f"실패: {fail_count}개")
    print(f"\n결과 파일 위치: {TITLE_DIR}")
    print(f"추가된 컬럼명: {SIMILARITY_COLUMN}")

    # 샘플 결과 확인
    if news_files:
        print("\n" + "=" * 80)
        print("샘플 결과 확인")
        print("=" * 80)

        # 첫 번째 파일 샘플 출력
        sample_file = news_files[0]
        df_sample = pd.read_parquet(sample_file)

        print(f"\n파일: {sample_file.name}")
        print(f"컬럼: {list(df_sample.columns)}")

        if SIMILARITY_COLUMN in df_sample.columns:
            print(f"\n{SIMILARITY_COLUMN} 통계:")
            print(df_sample[SIMILARITY_COLUMN].describe())

            print(f"\n상위 3개 유사도:")
            top_3 = df_sample.nlargest(3, SIMILARITY_COLUMN)[['title', SIMILARITY_COLUMN]]
            for idx, row in top_3.iterrows():
                print(f"  [{row[SIMILARITY_COLUMN]:.4f}] {row['title'][:50]}...")


if __name__ == "__main__":
    main()
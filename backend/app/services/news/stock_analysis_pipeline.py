import pandas as pd
from gnews import GNews
from transformers import pipeline
from tqdm import tqdm

# ==============================================================================
# STEP 1: 데이터 구조화 및 설정 (Configuration)
# ==============================================================================
# 분석할 테마와 종목을 딕셔너리 형태로 구조화하여 관리의 용이성을 높입니다.
THEMES_STOCKS = {
    '반도체': ['삼성전자', 'SK하이닉스', '한미반도체', '이수페타시스', 'DB하이텍'],
    'AI (인공지능)': ['이스트소프트', '솔트룩스', '마음AI', '폴라리스AI', '코난테크놀로지'],
    '로봇': ['두산로보틱스', '레인보우로보틱스', '유진로봇', '티로보틱스', '휴림로봇'],
    '바이오/헬스케어': ['셀트리온', '삼성바이오로직스', '유한양행', 'SK바이오팜', '알테오젠'],
    '전기차/2차전지': ['LG에너지솔루션', '삼성SDI', '에코프로비엠', '포스코퓨처엠', 'SK이노베이션']
}

# 뉴스 검색 기간 설정
START_DATE = (2023, 7, 1)
END_DATE = (2025, 9, 30)

# ==============================================================================
# STEP 2: 뉴스 데이터 수집 자동화 (Data Collection)
# ==============================================================================
def collect_all_news(themes_stocks_dict):
    """
    설정된 모든 테마와 종목에 대한 뉴스를 수집하여 단일 DataFrame으로 반환합니다.
    """
    google_news = GNews(language='ko', country='KR')
    google_news.start_date = START_DATE
    google_news.end_date = END_DATE

    all_news = []

    # tqdm을 사용하여 수집 진행 상황을 시각적으로 표시합니다.
    for theme, stocks in tqdm(themes_stocks_dict.items(), desc="테마별 뉴스 수집 중"):
        for stock in stocks:
            print(f"'{theme}' 테마의 '{stock}' 뉴스 수집 시작...")
            news_articles = google_news.get_news(stock)
            if news_articles:
                df = pd.DataFrame(news_articles)
                df['theme'] = theme
                df['stock'] = stock
                all_news.append(df)
            else:
                print(f"'{stock}'에 대한 뉴스를 찾을 수 없습니다.")

    if not all_news:
        return pd.DataFrame()

    return pd.concat(all_news, ignore_index=True)

# ==============================================================================
# STEP 3: 뉴스 감성 분석 및 '뉴스 온도' 정량화 (Sentiment Analysis & Scoring)
# ==============================================================================
def analyze_sentiment_and_score(news_df):
    """
    뉴스 DataFrame에 감성 분석을 수행하고, 종목별 '뉴스 온도'를 계산합니다.
    """
    if news_df.empty:
        print("분석할 뉴스가 없습니다.")
        return pd.DataFrame(columns=['stock', 'theme', 'positive', 'negative', 'neutral', 'total_articles', 'news_temperature'])

    # 한국어 금융 특화 감성 분석 모델 로드
    sentiment_analyzer = pipeline("sentiment-analysis", model="snunlp/KR-FinBert-SC")

    def get_sentiment(text):
        if text and isinstance(text, str):
            try:
                # 긴 텍스트는 모델 최대 길이에 맞게 자릅니다.
                return sentiment_analyzer(text[:512])[0]['label']
            except Exception as e:
                return 'neutral'
        return 'neutral'

    # 'title' 컬럼에 감성 분석 적용 (진행률 표시)
    tqdm.pandas(desc="뉴스 제목 감성 분석 중")
    news_df['sentiment'] = news_df['title'].progress_apply(get_sentiment)

    # 종목별 감성 수치 집계
    sentiment_summary = news_df.groupby(['stock', 'theme', 'sentiment']).size().unstack(fill_value=0)
    sentiment_summary = sentiment_summary.reindex(columns=['positive', 'negative', 'neutral'], fill_value=0)

    # 총 기사 수 계산
    sentiment_summary['total_articles'] = sentiment_summary.sum(axis=1)

    # '뉴스 온도' 계산: (긍정 뉴스 수 - 부정 뉴스 수) / 전체 뉴스 수
    sentiment_summary['news_temperature'] = (sentiment_summary['positive'] - sentiment_summary['negative']) / sentiment_summary['total_articles']
    
    return sentiment_summary.reset_index()

# ==============================================================================
# STEP 4: 재무 데이터 분석 및 '재무 점수' 수치화 (Financial Scoring - Placeholder)
# ==============================================================================
def get_financial_score(stock_name):
    """
    재무제표를 분석하여 재무 점수를 반환하는 Placeholder 함수입니다.
    실제 구현 시, 이 함수 내부에 yfinance, DART API 등을 활용한 분석 로직을 추가해야 합니다.
    """
    # 예시: 임의의 점수를 반환 (0.0 ~ 1.0 사이)
    import random
    return round(random.uniform(0.3, 0.9), 2)

# ==============================================================================
# STEP 5: 총점 산출 및 최종 순위 선정 (Final Scoring & Ranking)
# ==============================================================================
def calculate_final_rank(result_df):
    """
    뉴스 온도와 재무 점수를 합산하여 최종 순위를 매깁니다.
    """
    if result_df.empty:
        print("순위를 계산할 데이터가 없습니다.")
        return pd.DataFrame()

    # 재무 점수 추가
    result_df['financial_score'] = result_df['stock'].apply(get_financial_score)

    # 최종 점수 계산 (뉴스 온도: -1~1, 재무 점수: 0~1 이므로 스케일링하여 합산)
    # 뉴스 온도는 가중치 1, 재무 점수는 가중치 2로 설정 (조정 가능)
    result_df['total_score'] = (result_df['news_temperature'] * 1) + (result_df['financial_score'] * 2)

    # 최종 점수 기준으로 내림차순 정렬
    final_ranking = result_df.sort_values(by='total_score', ascending=False).reset_index(drop=True)
    
    return final_ranking

# ==============================================================================
# 메인 실행 로직 (Main Execution Logic)
# ==============================================================================
if __name__ == '__main__':
    # Step 2: 뉴스 데이터 수집
    collected_news_df = collect_all_news(THEMES_STOCKS)
    
    if not collected_news_df.empty:
        print(f"\n총 {len(collected_news_df)}개의 뉴스 기사를 수집했습니다.")
        
        # Step 3: 감성 분석 및 뉴스 온도 계산
        news_analysis_result = analyze_sentiment_and_score(collected_news_df)
        print("\n[종목별 뉴스 감성 분석 및 뉴스 온도]")
        print(news_analysis_result)
        
        # Step 4 & 5: 최종 점수 및 순위 계산
        final_ranked_df = calculate_final_rank(news_analysis_result)
        print("\n[최종 기업 점수 및 순위]")
        print(final_ranked_df[['stock', 'theme', 'news_temperature', 'financial_score', 'total_score']])
    else:
        print("수집된 뉴스가 없어 분석을 종료합니다.")

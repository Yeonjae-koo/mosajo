

from gnews import GNews
import pandas as pd

# Create a GNews object (language: Korean, country: South Korea)
google_news = GNews(language='ko', country='KR')

# Set a specific period (YYYY, M, D)
google_news.start_date = (2023, 7, 1)
google_news.end_date = (2025, 9, 30)

# Search for news with a specific keyword (e.g., Samsung Electronics)
news_articles = google_news.get_news('삼성전자')

# Convert results to a DataFrame
news_df = pd.DataFrame(news_articles)
print(news_df[['published date', 'title', 'description']].head())


import yfinance as yf

# Download Samsung Electronics stock data for the specified period
samsung_stock = yf.download('005930.KS', start='2023-07-01', end='2025-09-30')
print(samsung_stock.head())


from transformers import pipeline

# Load a Korean sentiment analysis model
sentiment_analyzer = pipeline("sentiment-analysis", model="snunlp/KR-FinBert-SC")

# Apply sentiment analysis to news titles
def get_sentiment(text):
    if text and isinstance(text, str):
        result = sentiment_analyzer(text)
        return result[0]['label']
    return 'neutral' # Treat empty text as neutral

news_df['sentiment'] = news_df['title'].apply(get_sentiment)
print(news_df[['title', 'sentiment']].head())
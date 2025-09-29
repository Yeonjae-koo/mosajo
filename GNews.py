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
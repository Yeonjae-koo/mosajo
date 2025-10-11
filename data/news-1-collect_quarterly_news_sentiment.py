#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quarterly News Sentiment Analysis for Korean Stocks
Collects news sentiment data from Q1 2023 to Q2 2025 using GNews API
"""

import os
import time
import pandas as pd
from gnews import GNews
from transformers import pipeline
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Define quarterly date ranges
# Q1: 4/1 ~ 5/15, Q2: 5/16 ~ 8/14, Q3: 8/15 ~ 11/15, Q4: 11/16 ~ 3/31
QUARTERS = {
    '2023Q1': ((2023, 4, 1), (2023, 5, 15)),
    '2023Q2': ((2023, 5, 16), (2023, 8, 14)),
    '2023Q3': ((2023, 8, 15), (2023, 11, 15)),
    '2023Q4': ((2023, 11, 16), (2024, 3, 31)),
    '2024Q1': ((2024, 4, 1), (2024, 5, 15)),
    '2024Q2': ((2024, 5, 16), (2024, 8, 14)),
    '2024Q3': ((2024, 8, 15), (2024, 11, 15)),
    '2024Q4': ((2024, 11, 16), (2025, 3, 31)),
    '2025Q1': ((2025, 4, 1), (2025, 5, 15)),
    '2025Q2': ((2025, 5, 16), (2025, 8, 14))
}

def load_companies():
    """Load company data from CSV file"""
    df = pd.read_csv('./data/no-etc-naver_theme_stocks.csv', dtype={
        'stock_code': str,
        'corp_code': str
    })

    # Ensure corp_code is 8 digits and stock_code is 6 digits
    df['corp_code'] = df['corp_code'].str.zfill(8)
    df['stock_code'] = df['stock_code'].str.zfill(6)

    return df

def get_processed_companies(output_dir='./data/news/before'):
    """Get list of already processed companies"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
        return set()

    processed = set()
    for filename in os.listdir(output_dir):
        if filename.startswith('news_sentiment_analysis-') and filename.endswith('.csv'):
            company_name = filename.replace('news_sentiment_analysis-', '').replace('.csv', '')
            processed.add(company_name)

    return processed

def get_existing_data(company_name, output_dir='./data/news/before'):
    """Load existing data for a company if it exists"""
    output_path = os.path.join(output_dir, f'news_sentiment_analysis-{company_name}.csv')
    if os.path.exists(output_path):
        try:
            df = pd.read_csv(output_path)
            return df
        except:
            return pd.DataFrame()
    return pd.DataFrame()

def check_quarter_exists(existing_df, quarter):
    """Check if data for a specific quarter already exists"""
    if existing_df.empty:
        return False

    # Parse published dates to check quarter coverage
    existing_df['published_date_parsed'] = pd.to_datetime(existing_df['published date'], errors='coerce')

    start_date, end_date = QUARTERS[quarter]
    start_datetime = datetime(start_date[0], start_date[1], start_date[2])
    end_datetime = datetime(end_date[0], end_date[1], end_date[2])

    # Check if any data exists in this quarter's date range
    quarter_data = existing_df[
        (existing_df['published_date_parsed'] >= start_datetime) &
        (existing_df['published_date_parsed'] <= end_datetime)
    ]

    return not quarter_data.empty

def collect_news_for_quarter(company_name, quarter, max_retries=3):
    """Collect news for a specific company and quarter"""
    start_date, end_date = QUARTERS[quarter]

    for attempt in range(max_retries):
        try:
            # Create GNews object with Korean settings
            google_news = GNews(language='ko', country='KR', max_results=100)
            google_news.start_date = start_date
            google_news.end_date = end_date

            # Search for news
            news_articles = google_news.get_news(company_name)

            if not news_articles:
                print(f"  No news found for {quarter}")
                return pd.DataFrame()

            # Convert to DataFrame
            news_df = pd.DataFrame(news_articles)

            # Add quarter information for tracking
            news_df['quarter'] = quarter

            print(f"  Found {len(news_df)} articles for {quarter}")
            return news_df

        except Exception as e:
            print(f"  Error collecting news for {quarter} (attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(5)  # Wait before retry
            else:
                print(f"  Failed to collect news for {quarter} after {max_retries} attempts")
                return pd.DataFrame()

def analyze_sentiment(text, sentiment_analyzer):
    """Analyze sentiment of text using KR-FinBert-SC model"""
    if text and isinstance(text, str):
        try:
            # Truncate text if too long (model has max token limit)
            if len(text) > 500:
                text = text[:500]

            result = sentiment_analyzer(text)
            label = result[0]['label']

            # Map labels to consistent format
            label_mapping = {
                'positive': 'positive',
                'POSITIVE': 'positive',
                'negative': 'negative',
                'NEGATIVE': 'negative',
                'neutral': 'neutral',
                'NEUTRAL': 'neutral'
            }

            return label_mapping.get(label, 'neutral')
        except:
            return 'neutral'
    return 'neutral'

def process_company(company_row, sentiment_analyzer, output_dir='./data/news/before'):
    """Process all quarters for a single company"""
    company_name = company_row['stock_name']
    stock_code = company_row['stock_code']
    corp_code = company_row['corp_code']

    print(f"\nProcessing {company_name} (stock: {stock_code}, corp: {corp_code})")

    # Check existing data
    existing_df = get_existing_data(company_name, output_dir)
    all_news_df = existing_df.copy() if not existing_df.empty else pd.DataFrame()

    # Process each quarter
    for quarter in QUARTERS.keys():
        # Check if quarter already processed
        if not existing_df.empty and check_quarter_exists(existing_df, quarter):
            print(f"  {quarter} already processed, skipping...")
            continue

        print(f"  Processing {quarter}...")

        # Collect news for this quarter
        quarter_news = collect_news_for_quarter(company_name, quarter)

        if not quarter_news.empty:
            # Apply sentiment analysis
            print(f"  Analyzing sentiment for {len(quarter_news)} articles...")
            quarter_news['sentiment'] = quarter_news['title'].apply(
                lambda x: analyze_sentiment(x, sentiment_analyzer)
            )

            # Append to all news
            if all_news_df.empty:
                all_news_df = quarter_news
            else:
                all_news_df = pd.concat([all_news_df, quarter_news], ignore_index=True)

            # Save after each quarter (incremental save)
            save_company_data(all_news_df, company_name, output_dir)
            print(f"  Saved data for {quarter}")

        # Add delay to avoid rate limiting
        time.sleep(2)

    print(f"Completed processing {company_name}")
    return all_news_df

def save_company_data(df, company_name, output_dir='./data/news/before'):
    """Save company sentiment data to CSV"""
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)

    # Select and order columns to match sample format
    columns_to_save = ['title', 'description', 'published date', 'url', 'publisher', 'sentiment']

    # Check which columns exist
    available_columns = [col for col in columns_to_save if col in df.columns]

    # Create final dataframe with available columns
    final_df = df[available_columns].copy()

    # Save to CSV
    output_path = os.path.join(output_dir, f'news_sentiment_analysis-{company_name}.csv')
    final_df.to_csv(output_path, index=False, encoding='utf-8-sig')

    print(f"  Saved {len(final_df)} total articles to {output_path}")

def main():
    """Main execution function"""
    print("=" * 60)
    print("Quarterly News Sentiment Analysis")
    print("Period: Q1 2023 - Q2 2025")
    print("=" * 60)

    # Load sentiment analyzer
    print("\nLoading sentiment analysis model...")
    try:
        sentiment_analyzer = pipeline("sentiment-analysis", model="snunlp/KR-FinBert-SC")
        print("Model loaded successfully")
    except Exception as e:
        print(f"Error loading model: {e}")
        print("Please install required packages: pip install transformers torch")
        return

    # Load company data
    print("\nLoading company data...")
    companies_df = load_companies()
    print(f"Found {len(companies_df)} companies to process")

    # Get already processed companies
    processed_companies = get_processed_companies()
    if processed_companies:
        print(f"Found {len(processed_companies)} already processed companies")

    # Process each company
    for idx, row in companies_df.iterrows():
        company_name = row['stock_name']

        # Check if fully processed (has data for all quarters)
        existing_df = get_existing_data(company_name)
        if not existing_df.empty:
            # Check if all quarters are present
            all_quarters_present = True
            for quarter in QUARTERS.keys():
                if not check_quarter_exists(existing_df, quarter):
                    all_quarters_present = False
                    break

            if all_quarters_present:
                print(f"\nSkipping {company_name} - already fully processed")
                continue

        try:
            # Process the company
            process_company(row, sentiment_analyzer)

            # Add delay between companies
            time.sleep(3)

        except KeyboardInterrupt:
            print("\n\nProcess interrupted by user")
            print(f"Last processed company: {company_name}")
            print("You can restart the script to continue from where it left off")
            break
        except Exception as e:
            print(f"\nError processing {company_name}: {e}")
            print("Continuing with next company...")
            continue

    print("\n" + "=" * 60)
    print("Processing complete!")
    print("=" * 60)

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
News Sentiment Importance Scoring using Google Gemini API
Scores news articles based on their impact on company stock prices (-1.0 to 1.0)
"""

import os
import sys
import time
import json
import pandas as pd
import google.generativeai as genai
from pathlib import Path
from dotenv import load_dotenv
import warnings
warnings.filterwarnings('ignore')

# Load environment variables from .env.local
load_dotenv('.env.local')

# Configuration
NEWS_DIR = './data/news/before'
MAPPING_FILE = './data/no-etc-naver_theme_stocks.csv'
GEMINI_MODEL = 'gemini-2.5-flash-lite'
REQUEST_DELAY = 1.0  # Delay between API calls (seconds) to avoid rate limits
MAX_RETRIES = 3
RETRY_DELAY = 5

# Prompt template
PROMPT_TEMPLATE = """#Role
You are a top-tier analyst specializing in the {core_business} sector.

#Mission
Evaluate the 'actual importance' of the given news on '{company_name}'s' core business and future stock price. Score it on a scale from -1.0 (very negative) to 1.0 (very positive), and provide a brief explanation for your score.

#Rules
Core Business Relevance: For news directly related to the '{core_business}' (e.g., new technology development, major contracts, earnings announcements, key regulatory changes, factory expansions), assign a score with a high absolute value (positive for good news, negative for bad news).
Non-Core Business Relevance: For news with low relevance to the core business (e.g., celebrity endorsement deals, CSR activities, one-off events, executives' personal lives), assign a low score close to 0.
Output Format: The result must be returned exclusively in the following JSON format: {{"score": float, "reason": "string"}}

#Examples
News: "{company_name} succeeds in developing a game-changing next-generation technology in the {core_business}" Result: {{"score": 0.9, "reason": "A significant achievement that secures a technological advantage in the core business sector."}}
News: "Production line at {company_name}'s main factory completely halted due to fire" Result: {{"score": -0.85, "reason": "A serious negative event causing direct disruption to core product manufacturing."}}
News: "{company_name} donates 1 billion won to charity for the year-end holidays" Result: {{"score": 0.05, "reason": "Positive for corporate image, but has a negligible impact on core business fundamentals."}}

#Task
Analysis Target
Company Name: {company_name}
Core Business Sector: {core_business}

News to Analyze
Title: {news_title}
Content: {news_description}

#Result
"""

def setup_gemini_api():
    """Initialize Gemini API with API key from environment variable"""
    api_key = os.getenv('GOOGLE_API_KEY')
    if not api_key:
        raise ValueError("GOOGLE_API_KEY environment variable not set. Please set it before running this script.")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(GEMINI_MODEL)
    return model

def load_company_mapping():
    """Load company name to core business sector mapping"""
    try:
        df = pd.read_csv(MAPPING_FILE, dtype={'stock_code': str, 'corp_code': str})
        # Create mapping: company name -> category
        mapping = dict(zip(df['stock_name'], df['category']))
        print(f"✓ Loaded mapping for {len(mapping)} companies")
        return mapping
    except Exception as e:
        print(f"✗ Error loading company mapping: {e}")
        return {}

def extract_company_name(filename):
    """Extract company name from filename: news_sentiment_analysis-{company}.csv"""
    # Remove prefix and suffix
    name = filename.replace('news_sentiment_analysis-', '').replace('.csv', '')
    return name

def call_gemini_api(model, company_name, core_business, news_title, news_description, retries=MAX_RETRIES):
    """Call Gemini API to score news importance"""

    # Build prompt
    prompt = PROMPT_TEMPLATE.format(
        company_name=company_name,
        core_business=core_business,
        news_title=news_title,
        news_description=news_description
    )

    for attempt in range(retries):
        try:
            response = model.generate_content(prompt)

            # Extract JSON from response
            response_text = response.text.strip()

            # Try to find JSON in the response
            # Sometimes the model wraps JSON in markdown code blocks
            if '```json' in response_text:
                # Extract JSON from code block
                json_start = response_text.find('```json') + 7
                json_end = response_text.find('```', json_start)
                response_text = response_text[json_start:json_end].strip()
            elif '```' in response_text:
                # Generic code block
                json_start = response_text.find('```') + 3
                json_end = response_text.find('```', json_start)
                response_text = response_text[json_start:json_end].strip()

            # Parse JSON
            result = json.loads(response_text)

            # Validate response structure
            if 'score' not in result or 'reason' not in result:
                raise ValueError(f"Invalid response structure: {result}")

            # Validate score range
            score = float(result['score'])
            if score < -1.0 or score > 1.0:
                print(f"  ⚠ Score {score} out of range, clipping to [-1, 1]")
                score = max(-1.0, min(1.0, score))
                result['score'] = score

            return result

        except json.JSONDecodeError as e:
            print(f"  ⚠ JSON parse error (attempt {attempt+1}/{retries}): {e}")
            print(f"    Response: {response_text[:200]}")
            if attempt < retries - 1:
                time.sleep(RETRY_DELAY)
            else:
                return {"score": 0.0, "reason": f"API response parse error: {str(e)}"}

        except Exception as e:
            print(f"  ⚠ API call error (attempt {attempt+1}/{retries}): {e}")
            if attempt < retries - 1:
                time.sleep(RETRY_DELAY)
            else:
                return {"score": 0.0, "reason": f"API call failed: {str(e)}"}

    return {"score": 0.0, "reason": "Max retries exceeded"}

def process_csv_file(file_path, model, company_mapping):
    """Process a single CSV file and add sentiment scores"""

    filename = os.path.basename(file_path)
    company_name = extract_company_name(filename)

    # Get core business sector
    core_business = company_mapping.get(company_name)
    if not core_business:
        print(f"  ⚠ No mapping found for '{company_name}', skipping...")
        return False

    print(f"\n{'='*80}")
    print(f"Processing: {company_name} ({core_business})")
    print(f"File: {filename}")
    print(f"{'='*80}")

    try:
        # Load CSV
        df = pd.read_csv(file_path)

        # Add columns if they don't exist
        if 'sentiment_score' not in df.columns:
            df['sentiment_score'] = None
        if 'sentiment_reason' not in df.columns:
            df['sentiment_reason'] = None

        # Find unprocessed rows (where sentiment_score is null/empty)
        unprocessed_mask = df['sentiment_score'].isna() | (df['sentiment_score'] == '')
        unprocessed_indices = df[unprocessed_mask].index.tolist()

        total_rows = len(df)
        unprocessed_count = len(unprocessed_indices)
        processed_count = total_rows - unprocessed_count

        print(f"Total rows: {total_rows} | Already processed: {processed_count} | To process: {unprocessed_count}")

        if unprocessed_count == 0:
            print("✓ All rows already processed, skipping...")
            return True

        # Process each unprocessed row
        for idx, row_idx in enumerate(unprocessed_indices, 1):
            row = df.loc[row_idx]

            news_title = str(row.get('title', ''))
            news_description = str(row.get('description', ''))

            # Skip if title and description are both empty
            if not news_title and not news_description:
                print(f"  [{idx}/{unprocessed_count}] Row {row_idx}: Empty news, skipping...")
                df.at[row_idx, 'sentiment_score'] = 0.0
                df.at[row_idx, 'sentiment_reason'] = "Empty news content"
                continue

            print(f"  [{idx}/{unprocessed_count}] Row {row_idx}: Processing...")

            # Call Gemini API
            result = call_gemini_api(model, company_name, core_business, news_title, news_description)

            # Update dataframe
            df.at[row_idx, 'sentiment_score'] = result['score']
            df.at[row_idx, 'sentiment_reason'] = result['reason']

            print(f"    Score: {result['score']:.2f} | Reason: {result['reason'][:80]}...")

            # Rate limiting
            time.sleep(REQUEST_DELAY)

        # Save updated CSV
        df.to_csv(file_path, index=False, encoding='utf-8-sig')
        print(f"\n✓ Completed: {company_name} ({unprocessed_count} rows processed)")
        print(f"✓ Saved to: {file_path}")

        return True

    except Exception as e:
        print(f"✗ Error processing {filename}: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main processing function"""

    print("="*80)
    print("News Sentiment Importance Scoring with Google Gemini API")
    print("="*80)

    # Setup
    print("\n[1/3] Setting up...")
    try:
        model = setup_gemini_api()
        print(f"✓ Gemini API initialized (model: {GEMINI_MODEL})")
    except Exception as e:
        print(f"✗ Failed to initialize Gemini API: {e}")
        sys.exit(1)

    print("\n[2/3] Loading company mapping...")
    company_mapping = load_company_mapping()
    if not company_mapping:
        print("✗ No company mapping loaded. Exiting...")
        sys.exit(1)

    print("\n[3/3] Scanning news files...")
    # Get all CSV files in the directory
    news_files = sorted(Path(NEWS_DIR).glob('news_sentiment_analysis-*.csv'))
    total_files = len(news_files)
    print(f"✓ Found {total_files} news files")

    if total_files == 0:
        print("✗ No news files found. Exiting...")
        sys.exit(1)

    # Process each file
    print("\n" + "="*80)
    print("Starting processing...")
    print("="*80)

    success_count = 0
    skip_count = 0
    error_count = 0

    for idx, file_path in enumerate(news_files, 1):
        print(f"\n[{idx}/{total_files}] Processing file...")

        result = process_csv_file(str(file_path), model, company_mapping)

        if result:
            success_count += 1
        else:
            # Check if it was skipped (no mapping) or error
            filename = os.path.basename(file_path)
            company_name = extract_company_name(filename)
            if company_name not in company_mapping:
                skip_count += 1
            else:
                error_count += 1

    # Summary
    print("\n" + "="*80)
    print("PROCESSING COMPLETE")
    print("="*80)
    print(f"Total files: {total_files}")
    print(f"✓ Successfully processed: {success_count}")
    print(f"⊘ Skipped (no mapping): {skip_count}")
    print(f"✗ Errors: {error_count}")
    print("="*80)

if __name__ == "__main__":
    main()

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re

# 기존에 수집한 테마 목록 읽기
themes_df = pd.read_csv('naver_themes.csv')

print(f"총 {len(themes_df)}개 테마의 구성 종목 크롤링 시작...\n")

all_theme_stocks = []

# 각 테마별로 상세 페이지 크롤링
for idx, theme in themes_df.iterrows():
    theme_code = theme['theme_code']
    theme_name = theme['theme_name']

    print(f"[{idx+1}/{len(themes_df)}] {theme_name} (코드: {theme_code}) 크롤링 중...")

    # 테마 상세 페이지 URL
    url = f'https://finance.naver.com/sise/sise_group_detail.naver?type=theme&no={theme_code}'

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # 종목 테이블 찾기
        table = soup.find('table', class_='type_5')

        if table:
            rows = table.find_all('tr')

            stock_count = 0
            for row in rows:
                cols = row.find_all('td')

                # 종목 데이터가 있는 행
                if len(cols) >= 4:
                    # 종목명 추출
                    stock_link = cols[0].find('a')

                    if stock_link:
                        stock_name = stock_link.text.strip()
                        stock_code = stock_link.get('href', '').split('code=')[-1]

                        # 현재가 - 숫자만 추출
                        price_text = cols[1].text.strip()
                        price = re.sub(r'[^0-9,]', '', price_text)

                        # 전일대비 - 숫자와 부호만 추출
                        change_elem = cols[2].find('span')
                        if change_elem:
                            change_text = change_elem.text.strip()
                            # 상승/하락/보합 판단
                            if 'red' in change_elem.get('class', []):
                                change = '+' + re.sub(r'[^0-9,]', '', change_text)
                            elif 'blue' in change_elem.get('class', []):
                                change = '-' + re.sub(r'[^0-9,]', '', change_text)
                            else:
                                change = re.sub(r'[^0-9,]', '', change_text)
                        else:
                            change = cols[2].text.strip()

                        # 등락률 - span에서 추출
                        rate_elem = cols[3].find('span')
                        if rate_elem:
                            rate = rate_elem.text.strip()
                        else:
                            rate = cols[3].text.strip()

                        all_theme_stocks.append({
                            'theme_code': theme_code,
                            'theme_name': theme_name,
                            'stock_code': stock_code,
                            'stock_name': stock_name,
                            'price': price,
                            'change': change,
                            'rate': rate
                        })

                        stock_count += 1

            print(f"  → {stock_count}개 종목 수집")
        else:
            print(f"  → 테이블을 찾을 수 없음")

        time.sleep(0.3)  # 서버 부하 방지

    except Exception as e:
        print(f"  → 크롤링 실패: {e}")

# DataFrame 생성
df_theme_stocks = pd.DataFrame(all_theme_stocks)

# CSV 저장
output_file = 'naver_theme_stocks.csv'
df_theme_stocks.to_csv(output_file, index=False, encoding='utf-8-sig')

print(f"\n{'='*70}")
print(f"크롤링 완료!")
print(f"총 {len(df_theme_stocks)}개 종목-테마 매핑 수집")
print(f"파일 저장: {output_file}")

# 통계
print(f"\n통계:")
print(f"  - 총 테마 수: {df_theme_stocks['theme_name'].nunique()}개")
print(f"  - 총 종목 수: {df_theme_stocks['stock_name'].nunique()}개")
print(f"  - 평균 테마당 종목 수: {len(df_theme_stocks) / df_theme_stocks['theme_name'].nunique():.1f}개")

# 샘플 출력
print(f"\n샘플 (첫 번째 테마):")
first_theme = df_theme_stocks[df_theme_stocks['theme_code'] == df_theme_stocks.iloc[0]['theme_code']]
print(f"\n{first_theme.iloc[0]['theme_name']} ({len(first_theme)}개 종목):")
print(first_theme[['stock_name', 'stock_code', 'price', 'change', 'rate']].head(10).to_string(index=False))

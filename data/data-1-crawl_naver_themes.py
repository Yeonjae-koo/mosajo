import requests
from bs4 import BeautifulSoup
import pandas as pd
import time

# 네이버 증권 테마 페이지 크롤링
base_url = 'https://finance.naver.com/sise/theme.naver'

all_themes = []

print("네이버 증권 테마 정보 크롤링 시작...\n")

# 1~7페이지 크롤링
for page in range(1, 8):
    print(f"{page}페이지 크롤링 중...")

    params = {'page': page}
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    try:
        response = requests.get(base_url, params=params, headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # 테마 테이블 찾기 (class가 'type_1 theme'인 테이블)
        table = soup.find('table', class_='type_1')

        if table:
            rows = table.find_all('tr')

            for row in rows:
                cols = row.find_all('td')

                # 테마 데이터가 있는 행 (td가 있고 첫 번째 td에 링크가 있는 경우)
                if len(cols) >= 6:
                    theme_link = cols[0].find('a')

                    if theme_link:
                        theme_name = theme_link.text.strip()
                        theme_code = theme_link.get('href', '').split('no=')[-1]

                        # 전일대비 등락률 추출
                        change_elem = cols[1].find('span')
                        change_text = change_elem.text.strip() if change_elem else cols[1].text.strip()

                        # 최근3일 등락률 추출
                        recent_3days_elem = cols[2].find('span')
                        recent_3days_text = recent_3days_elem.text.strip() if recent_3days_elem else cols[2].text.strip()

                        # 등락현황 (상승/보합/하락)
                        up_count = cols[3].text.strip()
                        neutral_count = cols[4].text.strip()
                        down_count = cols[5].text.strip()

                        # 주도주 추출
                        leading_stocks = []
                        if len(cols) >= 8:
                            for i in [6, 7]:
                                stock_link = cols[i].find('a')
                                if stock_link:
                                    leading_stocks.append(stock_link.text.strip())

                        all_themes.append({
                            'theme_code': theme_code,
                            'theme_name': theme_name,
                            'change_rate': change_text,
                            'recent_3days_rate': recent_3days_text,
                            'up_count': up_count,
                            'neutral_count': neutral_count,
                            'down_count': down_count,
                            'leading_stocks': ', '.join(leading_stocks),
                            'page': page
                        })

            print(f"{page}페이지 완료: {len([t for t in all_themes if t['page'] == page])}개 테마")

        time.sleep(0.5)  # 서버 부하 방지

    except Exception as e:
        print(f"{page}페이지 크롤링 실패: {e}")

# DataFrame 생성
df_themes = pd.DataFrame(all_themes)

# CSV 저장
output_file = 'naver_themes.csv'
df_themes.to_csv(output_file, index=False, encoding='utf-8-sig')

print(f"\n{'='*60}")
print(f"크롤링 완료!")
print(f"총 {len(df_themes)}개 테마 수집")
print(f"파일 저장: {output_file}")

print(f"\n테마 목록 샘플 (상위 20개):")
if len(df_themes) > 0:
    print(df_themes[['theme_name', 'change_rate', 'recent_3days_rate']].head(20).to_string(index=False))

print(f"\n전체 테마명 목록:")
for idx, theme in enumerate(df_themes['theme_name'], 1):
    print(f"{idx:3d}. {theme}")

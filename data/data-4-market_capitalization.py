import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import time
import csv

# 한국 주식은 .KS (KOSPI) 또는 .KQ (KOSDAQ) 붙여야 함
company_tickers = {
    '삼성전자': '005930.KS',
    'SK하이닉스': '000660.KS',
    '한미반도체': '042700.KQ',
    '이수페타시스': '007660.KS',
    'DB하이텍': '000990.KS',
    '이스트소프트': '047560.KQ',
    '솔트룩스': '304100.KQ',
    '마음AI': '377480.KQ',
    '코난테크놀로지': '123960.KQ',
    '폴라리스AI': '238090.KQ',
    '두산로보틱스': '454910.KQ',
    '레인보우로보틱스': '277810.KQ',
    '유진로봇': '056080.KQ',
    '티로보틱스': '117730.KQ',
    '휴림로봇': '090710.KQ',
    '삼성바이오로직스': '207940.KS',
    '유한양행': '000100.KS',
    '알테오젠': '196170.KQ',
    'LG에너지솔루션': '373220.KS',
    '삼성SDI': '006400.KS',
    '에코프로비엠': '247540.KQ',
    '포스코퓨처엠': '003670.KS',
    'SK이노베이션': '096770.KS'
}

# 날짜 리스트 (미래 날짜는 제외)
target_dates = [
    '2023-08-14',  # 8.15는 광복절이므로 전일로
    '2023-11-15',
    '2024-03-29',  # 3.30은 토요일이므로 금요일로
    '2024-05-15',
    '2024-08-14',  # 8.15는 광복절이므로 전일로
    '2024-11-15'
]

def get_market_cap_data(ticker, target_date):
    """특정 종목의 특정 날짜 시가총액 데이터를 가져오는 함수"""
    try:
        # 날짜 변환
        date_obj = datetime.strptime(target_date, '%Y-%m-%d')

        # 미래 날짜 체크
        if date_obj > datetime.now():
            print(f"  → 미래 날짜입니다: {target_date}")
            return None

        # yfinance 티커 객체 생성
        stock = yf.Ticker(ticker)

        # 날짜 범위 설정 (target_date 전후 5일)
        start_date = (date_obj - timedelta(days=5)).strftime('%Y-%m-%d')
        end_date = (date_obj + timedelta(days=5)).strftime('%Y-%m-%d')

        # 주가 데이터 가져오기
        hist = stock.history(start=start_date, end=end_date)

        if hist.empty:
            print(f"  → 데이터 없음")
            return None

        # target_date에 가장 가까운 거래일 찾기
        hist.index = pd.to_datetime(hist.index).date
        available_dates = hist.index.tolist()

        target_date_obj = date_obj.date()

        # 정확한 날짜가 있으면 사용
        if target_date_obj in available_dates:
            actual_date = target_date_obj
        else:
            # 없으면 가장 가까운 이전 거래일 찾기
            previous_dates = [d for d in available_dates if d <= target_date_obj]
            if not previous_dates:
                print(f"  → 이전 거래일 데이터 없음")
                return None
            actual_date = max(previous_dates)
            if actual_date != target_date_obj:
                print(f"  → {target_date} 휴장일, {actual_date} 데이터 사용")

        # 해당 날짜 데이터 가져오기
        close_price = hist.loc[actual_date, 'Close']
        volume = hist.loc[actual_date, 'Volume']

        # 발행주식수 정보 가져오기
        info = stock.info
        shares_outstanding = info.get('sharesOutstanding', None)

        if shares_outstanding is None:
            # 대체 방법: 거래량과 거래대금으로 추정
            shares_outstanding = info.get('impliedSharesOutstanding', None)
            if shares_outstanding is None:
                # floatShares 사용
                shares_outstanding = info.get('floatShares', None)
                if shares_outstanding is None:
                    print(f"  → 발행주식수 정보 없음, 종가만 저장")
                    # 발행주식수가 없어도 종가는 반환
                    return {
                        '실제날짜': actual_date.strftime('%Y-%m-%d'),
                        '종가': round(close_price),
                        '발행주식수': 0,  # 0으로 표시
                        '시가총액(원)': 0  # 계산 불가
                    }

        # 시가총액 계산 (종가 × 발행주식수)
        market_cap = close_price * shares_outstanding

        return {
            '실제날짜': actual_date.strftime('%Y-%m-%d'),
            '종가': round(close_price),
            '발행주식수': shares_outstanding,
            '시가총액(원)': round(market_cap)
        }

    except Exception as e:
        print(f"  → 오류 발생: {e}")
        return None

def main():
    """메인 실행 함수"""
    print("=" * 60)
    print("시가총액 데이터 수집 시작")
    print("=" * 60)

    results = []
    total = len(company_tickers) * len(target_dates)
    current = 0

    for company_name, ticker in company_tickers.items():
        print(f"\n[{company_name}] (종목코드: {ticker})")

        for date_str in target_dates:
            current += 1
            formatted_date = date_str.replace('-', '.')
            print(f"  {formatted_date} 처리 중... ({current}/{total})")

            data = get_market_cap_data(ticker, date_str)

            if data:
                results.append({
                    '날짜': formatted_date,
                    '기업명': company_name,
                    '종목코드': ticker.replace('.KS', '').replace('.KQ', ''),
                    '종가': data['종가'],
                    '발행주식수': data['발행주식수'],
                    '시가총액(원)': data['시가총액(원)']
                })
                print(f"    ✓ 성공: 종가 {data['종가']:,}원, 시가총액 {data['시가총액(원)']:,}원")

            # API 제한 방지를 위한 대기
            time.sleep(0.5)

    # CSV 파일로 저장
    if results:
        csv_filename = './market-capitalization.csv'
        with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
            fieldnames = ['날짜', '기업명', '종목코드', '종가', '발행주식수', '시가총액(원)']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            for row in results:
                writer.writerow(row)

        print(f"\n{'=' * 60}")
        print(f"✓ 데이터 수집 완료!")
        print(f"✓ 총 {len(results)}개의 데이터를 {csv_filename}에 저장했습니다.")
        print(f"{'=' * 60}")

        # 요약 통계
        df = pd.DataFrame(results)
        print(f"\n[요약 통계]")
        print(f"- 수집된 기업 수: {df['기업명'].nunique()}개")
        print(f"- 수집된 날짜 수: {df['날짜'].nunique()}개")
        print(f"- 전체 데이터 건수: {len(df)}건")

    else:
        print("\n⚠️ 수집된 데이터가 없습니다.")

if __name__ == "__main__":
    main()
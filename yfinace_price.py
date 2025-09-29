import yfinance as yf

# Download Samsung Electronics stock data for the specified period
samsung_stock = yf.download('005930.KS', start='2023-07-01', end='2025-09-30')
print(samsung_stock.head())
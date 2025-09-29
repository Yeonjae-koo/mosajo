import feedparser
# 전국 매일 신문
# 전체기사
#rss_url = "http://www.jeonmae.co.kr/rss/allArticle.xml"
# 인기기사
rss_url = "http://www.jeonmae.co.kr/rss/clickTop.xml"
feed = feedparser.parse(rss_url)

for entry in feed['entries']:
   # print(entry)
    print(entry['title'])
    # print(entry['link'])
    # print(entry['published'])
    # print(entry['summary'])



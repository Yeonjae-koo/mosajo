import csv
import pymysql

# ==== DB 연결 ====
conn = pymysql.connect(
    host="127.0.0.1",
    user="mosajo",
    password="0000",
    database="mosajo",
    charset="utf8mb4",
    autocommit=False,
)
cur = conn.cursor()

def read_rows(filename, columns):
    # encoding을 "utf-8-sig"로 변경
    with open(filename, newline='', encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        out = []
        for row in r:
            vals = []
            for c in columns:
                v = row[c]
                # created_at 빈 값은 None 처리
                if c == "created_at" and (v is None or v.strip() == ""):
                    v = None
                vals.append(v)
            out.append(tuple(vals))
    return out

def upsert(table, columns, rows, update_cols):
    """INSERT ... ON DUPLICATE KEY UPDATE ..."""
    placeholders = ", ".join(["%s"] * len(columns))
    colnames = ", ".join(columns)
    updates = ", ".join([f"{c}=VALUES({c})" for c in update_cols])
    sql = f"INSERT INTO {table} ({colnames}) VALUES ({placeholders}) ON DUPLICATE KEY UPDATE {updates}"
    cur.executemany(sql, rows)
    print(f"[UPSERT] {table}: {len(rows)} rows")

def replace_into(table, columns, rows):
    """REPLACE INTO (기존 있으면 삭제 후 새로 삽입)"""
    placeholders = ", ".join(["%s"] * len(columns))
    colnames = ", ".join(columns)
    sql = f"REPLACE INTO {table} ({colnames}) VALUES ({placeholders})"
    cur.executemany(sql, rows)
    print(f"[REPLACE] {table}: {len(rows)} rows")

try:
    # 외래키 일시 해제(순서 문제/브리지 편하게)
    cur.execute("SET FOREIGN_KEY_CHECKS=0")


    # 2) stock (PK: stock_id, UNIQUE: stock_corp_code, stock_code)
    rows = read_rows("stock.csv", ["stock_id", "stock_corp_code", "stock_name", "stock_code"])
    upsert("stock", ["stock_id", "stock_corp_code", "stock_name", "stock_code"], rows,
           update_cols=["stock_corp_code", "stock_name", "stock_code"])

    # 3) score (PK: score_id)  ※ 네 스키마에는 (stock_id, score_date) UNIQUE가 없으므로 score_id 기준으로 upsert
    rows = read_rows("score.csv", ["score_id", "stock_id", "score_finance", "score_news", "score_total", "score_date"])
    upsert("score",
           ["score_id", "stock_id", "score_finance", "score_news", "score_total", "score_date"],
           rows,
           update_cols=["stock_id", "score_finance", "score_news", "score_total", "score_date"])

    # 4) news_basis (PK: news_id, FK: score_id)
    rows = read_rows("news_basis.csv", ["news_id", "score_id", "news_reason"])
    upsert("news_basis", ["news_id", "score_id", "news_reason"], rows, update_cols=["score_id", "news_reason"])

    # 5) news_link (PK: news_link_id)
    rows = read_rows("news_link.csv", ["news_link_id", "news_title", "news_url"])
    upsert("news_link", ["news_link_id", "news_title", "news_url"], rows, update_cols=["news_title", "news_url"])

    # 6) theme_stock (브리지: PK(theme_id, stock_id)) → REPLACE로 간단히
    rows = read_rows("theme_stock.csv", ["theme_id", "stock_id", "created_at"])
    replace_into("theme_stock", ["theme_id", "stock_id", "created_at"], rows)

    # 7) news_basis_link (브리지: PK(news_id, news_link_id)) → REPLACE
    rows = read_rows("news_basis_link.csv", ["news_id", "news_link_id"])
    replace_into("news_basis_link", ["news_id", "news_link_id"], rows)

    cur.execute("SET FOREIGN_KEY_CHECKS=1")
    conn.commit()
    print("✅ ALL DONE")

except Exception as e:
    conn.rollback()
    raise
finally:
    cur.close()
    conn.close()

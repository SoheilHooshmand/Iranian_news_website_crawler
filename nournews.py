import csv
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import requests
import os

# === CONFIG ===
BASE_URL = "https://nournews.ir/fa/Search/?q=Text:%D8%A7%D8%B3%D8%AA|Service:allnews|Begin:1404-04-16|End:1404-07-16|&Page="
OUTPUT_FILE = "nournews_archive.csv"

# === SELENIUM SETUP ===
options = Options()
options.add_argument("--headless")
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
driver = webdriver.Chrome(options=options)

# === CSV SETUP ===

header = ["title", "published", "summary", "link", "body", "tags"]
if not os.path.exists(OUTPUT_FILE):
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)

def format_date(date_str):
    # Example: "چهارشنبه 1404/07/16 ساعت 09:44"
    try:
        parts = date_str.split("ساعت")
        date_part = parts[0].split()[-1]
        time_part = parts[1].strip() if len(parts) > 1 else "00:00"
        return f"{date_part.replace('/', '-')}-{time_part}:00"
    except Exception:
        return date_str

def get_article_content(link):
    """Fetch article body and tags"""
    try:
        resp = requests.get(link, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")

        # Extract article body
        body_div = soup.select_one("#body_body_lblNewsBody")
        body = body_div.get_text(" ", strip=True) if body_div else ""

        # Extract tags
        tags_div = soup.select("#body_body_news_Tags_lblTag a")
        tags = [a.get_text(strip=True) for a in tags_div] if tags_div else []
        tags_str = ", ".join(tags)
        return body, tags_str
    except Exception as e:
        print(f"[ERROR] Failed to fetch {link}: {e}")
        return "", ""

# === MAIN CRAWLER ===
page = 1
while True:
    url = f"{BASE_URL}{page}"
    print(f"[INFO] Crawling page {page} → {url}")

    driver.get(url)
    time.sleep(2)

    soup = BeautifulSoup(driver.page_source, "html.parser")
    news_list = soup.select(".news-list a")

    if not news_list:
        print("[INFO] No more news found. Stopping.")
        break

    for news in news_list:
        link = "https://nournews.ir/fa/" + news["href"].strip()
        title = news.select_one(".title").get_text(strip=True)
        summary = news.select_one(".desc").get_text(strip=True)
        date_raw = news.select_one(".date").get_text(strip=True)
        published = format_date(date_raw)

        body, tags = get_article_content(link)

        # === SAVE ROW IMMEDIATELY ===
        with open(OUTPUT_FILE, "a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow([title, published, summary, link, body, tags])
        print(f"[SAVED] {title}")

        time.sleep(1)  # be polite to the server

    page += 1
    time.sleep(2)

driver.quit()
print(f"[DONE] Crawl finished. Data saved to {OUTPUT_FILE}")

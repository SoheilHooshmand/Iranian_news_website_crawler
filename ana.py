import csv
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from persiantools import digits

BASE = "https://ana.ir"
START_DATE = "1404/04/09"
END_DATE   = "1404/07/09"

driver = webdriver.Chrome()

def normalize_published(date_str, time_str):
    date_str = digits.fa_to_en(date_str.strip())
    time_str = digits.fa_to_en(time_str.strip().replace("-", "").strip())
    return f"{date_str.replace('/', '-')} {time_str}:00"

with open("ana_news_archive.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    page = 1
    while True:
        url = (f"{BASE}/fa/archive?service_id=-1&sec_id=-1&cat_id=-1&rpp=20"
               f"&from_date={START_DATE}&to_date={END_DATE}&p={page}")
        print(f"===> Page {page}")
        driver.get(url)

        try:
            WebDriverWait(driver, 12).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.archive_content"))
            )
        except:
            print("⛔ No more news or failed to load.")
            break

        soup = BeautifulSoup(driver.page_source, "html.parser")
        items = soup.select("div.archive_content")
        if not items:
            break

        # ⬇️ Step 1: collect all links + publish times from archive page
        news_links = []
        for item in items:
            title_tag = item.select_one("a.linearNews_title")
            if not title_tag:
                continue
            link = BASE + title_tag.get("href")
            title = title_tag.get_text(strip=True)

            date_tag = item.select_one("span.tarikh_archive")
            time_tag = item.select_one("span.hours_archive")
            published = normalize_published(
                date_tag.get_text(strip=True) if date_tag else "",
                time_tag.get_text(strip=True) if time_tag else "00:00"
            )
            news_links.append((title, link, published))

        # ⬇️ Step 2: visit each link individually
        for title, link, published in news_links:
            driver.get(link)
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.news-detail"))
                )
            except:
                print("⚠️ Failed to load:", link)
                continue

            inner = BeautifulSoup(driver.page_source, "html.parser")

            # Summary
            summary_tag = inner.select_one("div.news-subtitle")
            summary = summary_tag.get_text(strip=True) if summary_tag else ""

            # Body
            body_parts = inner.select("div.item-text p, div.body p, article p")
            body = "\n".join([p.get_text(strip=True) for p in body_parts if p.get_text(strip=True)])

            # Tags
            tag_elems = inner.select("div.tags_title a.tags_item")
            tags = ", ".join([t.get_text(strip=True) for t in tag_elems]) if tag_elems else ""

            writer.writerow([title, published, summary, link, body, tags])
            print("Saved:", title[:70])

        # ⬇️ Step 3: go to next page
        next_btn = soup.select_one("a.next")
        if not next_btn:
            break
        page += 1
        time.sleep(2)

driver.quit()
print("✅ Done. All news saved.")

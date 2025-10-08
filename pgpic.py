import csv
import time
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from persiantools import digits

BASE = "https://pgpic.ir"

options = webdriver.ChromeOptions()
# options.add_argument('--headless')  # uncomment if you don’t want browser window
driver = webdriver.Chrome(options=options)

visited_links = set()

def normalize_published_jalali(text):
    """
    Convert pgpic.ir '29 تیر 1404 - 23:31' to Jalali YYYY-MM-DD:HH:MM:SS
    """
    if not text:
        return ""
    text = digits.fa_to_en(text.strip())

    parts = text.split()
    # Expected: ['29', 'تیر', '1404', '-', '23:31']
    if len(parts) < 5:
        return text

    day = int(parts[0])
    month_name = parts[1]
    year = int(parts[2])
    hm = parts[4]

    month_map = {
        "فروردین": 1, "اردیبهشت": 2, "خرداد": 3,
        "تیر": 4, "مرداد": 5, "شهریور": 6,
        "مهر": 7, "آبان": 8, "آذر": 9,
        "دی": 10, "بهمن": 11, "اسفند": 12,
    }
    month = month_map.get(month_name, 0)

    # handle time with or without colon
    if ":" in hm:
        h, m = hm.split(":")
    else:
        h, m = hm[:2], hm[2:]

    return f"{year:04d}-{month:02d}-{day:02d}:{h}:{m}:00"

with open("pgpic_archive.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "subtitle", "published", "summary", "link", "body"])

    for month in range(4, 8):  # loop month 4 to 7
        next_page = f"{BASE}/news/articleType/ArchiveView/month/{month}/year/1404"

        while next_page:
            print(f"===> Crawling archive: {next_page}")
            driver.get(next_page)
            WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.news-main-div-archive"))
            )
            soup = BeautifulSoup(driver.page_source, "html.parser")

            items = soup.select("div.news-main-div-archive")
            print(f"   Found {len(items)} news items")

            for item in items:
                link_tag = item.select_one("a[href*='/news/']")
                if not link_tag:
                    continue
                link = link_tag.get("href")
                if not link.startswith("http"):
                    link = urljoin(BASE, link)

                if link in visited_links:
                    continue
                visited_links.add(link)

                date_tag = item.select_one("h6.news-date-h")
                published = normalize_published_jalali(date_tag.get_text(strip=True)) if date_tag else ""

                subtitle = item.select_one("h6.news-secondary-title")
                subtitle = subtitle.get_text(strip=True) if subtitle else ""

                title_tag = item.select_one("h5.news-main-title-archive")
                title = title_tag.get_text(strip=True) if title_tag else ""

                summary_tag = item.select_one("p.news-main-p-archive")
                summary = summary_tag.get_text(strip=True) if summary_tag else ""

                # visit article page
                try:
                    driver.get(link)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div.ArticleView"))
                    )
                    inner = BeautifulSoup(driver.page_source, "html.parser")

                    body_parts = inner.select("div.news-single-content-p p")
                    body = "\n".join(p.get_text(strip=True) for p in body_parts)

                    writer.writerow([title, subtitle, published, summary, link, body])
                    print(f"   Saved: {title[:60]}")

                    time.sleep(1)  # polite delay
                except Exception as e:
                    print(f"   Error processing {link}: {e}")
                    continue

            # find next page link (look for 'بعدی')
            next_tag = soup.find("a", string="بعدی")
            if next_tag and "href" in next_tag.attrs:
                next_page = urljoin(BASE, next_tag["href"])
            else:
                next_page = None

driver.quit()
print("✅ Finished pgpic.ir crawl")

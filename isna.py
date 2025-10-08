import csv
from datetime import timedelta
from persiantools.jdatetime import JalaliDate
from persiantools import digits
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

BASE = "https://www.isna.ir"

START_DATE = JalaliDate(1404, 4, 5)
END_DATE = JalaliDate(1404, 7, 5)

options = webdriver.ChromeOptions()
# options.add_argument('--headless')
driver = webdriver.Chrome(options=options)

visited_links = set()

def normalize_published_jalali(text):
    """
    Convert ISNA 'Published' date string to Jalali YYYY-MM-DD:HH:MM:SS
    Examples:
      'پنجشنبه 5 تیر 1404 - 23:57'  → '1404-04-05:23:57:00'
      'پنجشنبه 5 تیر 1404 - 2357'   → '1404-04-05:23:57:00'
    """
    if not text:
        return ""

    text = text.replace("Published", "").strip()
    text = digits.fa_to_en(text)  # convert Persian digits → English

    parts = text.split()
    # Expected: [weekday, day, month, year, '-', HHMM/HH:MM]
    if len(parts) < 6:
        return text

    day = int(parts[1])
    month_name = parts[2]
    year = int(parts[3])
    hm = parts[5]

    month_map = {
        "فروردین": 1, "اردیبهشت": 2, "خرداد": 3,
        "تیر": 4, "مرداد": 5, "شهریور": 6,
        "مهر": 7, "آبان": 8, "آذر": 9,
        "دی": 10, "بهمن": 11, "اسفند": 12,
    }
    month = month_map.get(month_name, 0)

    # Fix time format: handle both 23:57 and 2357
    if ":" in hm:
        h, m = hm.split(":")
    else:
        h, m = hm[:2], hm[2:]

    try:
        return f"{year:04d}-{month:02d}-{day:02d}:{h}:{m}:00"
    except:
        return text



with open("isna_by_day.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    current = START_DATE
    while current <= END_DATE:
        day_str = current.strftime("%Y-%m-%d")   # 1404-07-05
        day_str_fa = digits.en_to_fa(day_str)    # ۱۴۰۴-۰۷-۰۵
        url = f"{BASE}/page/archive.xhtml?date={day_str_fa}"

        print(f"===> Crawling {day_str_fa}")
        try:
            driver.get(url)
            WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, "li.received, li.trans, li.coverage"))
            )
        except:
            print("   No news on this day.")
            current += timedelta(days=1)
            continue

        soup = BeautifulSoup(driver.page_source, "html.parser")
        items = soup.select("div.items ul li")

        print(f"   Found {len(items)} news items")

        for li in items:
            a = li.select_one("h3 a")
            if not a:
                continue
            link = urljoin(BASE, a.get("href"))
            title = a.get_text(strip=True)
            summary = li.select_one("p")
            summary = summary.get_text(strip=True) if summary else ""
            time_tag = li.select_one("time a")
            published = normalize_published_jalali(time_tag.get("title")) if time_tag else ""

            if link in visited_links:
                continue
            visited_links.add(link)

            try:
                driver.get(link)
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "h1.first-title"))
                )
                inner = BeautifulSoup(driver.page_source, "html.parser")

                # Article details
                article_title = inner.select_one("h1.first-title")
                article_title = article_title.get_text(strip=True) if article_title else title

                article_summary = inner.select_one("p.summary")
                article_summary = article_summary.get_text(strip=True) if article_summary else summary

                body_parts = inner.select("div.item-text p")
                body = "\n".join(p.get_text(strip=True) for p in body_parts)

                tags = ", ".join(t.get_text(strip=True) for t in inner.select("footer.tags ul li a"))

                writer.writerow([article_title, published, article_summary, link, body, tags])
                print(f"   Saved: {article_title[:60]}")

            except Exception as e:
                print(f"   Error processing {link}: {e}")
                continue

        current += timedelta(days=1)

driver.quit()
print("✅ Finished ISNA crawl")

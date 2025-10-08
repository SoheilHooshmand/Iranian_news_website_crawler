import csv
import time
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

# --- Configuration ---
BASE = "https://www.yjc.ir"
START_DATE = "1404/04/02"
END_DATE = "1404/07/02"
CSV_FILE = "yjc_news_full.csv"

# --- Setup WebDriver ---
driver = webdriver.Chrome()
# driver.maximize_window()

visited_links = set()

# --- Convert Persian calendar to datetime (simple placeholder: assumes YYYY/MM/DD as strings) ---
def daterange(start_date, end_date):
    current = start_date
    while current <= end_date:
        yield current
        current += timedelta(days=1)

# --- Parse dates ---
start_dt = datetime.strptime(START_DATE, "%Y/%m/%d")
end_dt = datetime.strptime(END_DATE, "%Y/%m/%d")

# --- Open CSV for writing ---
with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body"])

    # --- Loop day by day ---
    for single_date in daterange(start_dt, end_dt):
        day_str = single_date.strftime("%Y/%m/%d")
        page = 1

        while True:
            archive_url = (
                f"{BASE}/fa/archive?service_id=-1&sec_id=-1&cat_id=-1"
                f"&rpp=20&from_date={day_str}&to_date={day_str}&p={page}"
            )
            driver.get(archive_url)

            try:
                # Wait for articles to appear
                WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.linear_news, div.news-box"))
                )
            except:
                print(f"صفحه {page} در تاریخ {day_str} بارگذاری نشد یا خبری وجود ندارد")
                break

            # --- Scroll to load all articles ---
            last_height = driver.execute_script("return document.body.scrollHeight")
            while True:
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)
                new_height = driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height

            # --- Collect article links ---
            article_links = []
            articles = driver.find_elements(By.CSS_SELECTOR, "div.linear_news a, div.news-box a")
            for a_tag in articles:
                link = a_tag.get_attribute("href")
                if link not in visited_links:
                    visited_links.add(link)
                    article_links.append(link)

            if not article_links:
                break

            # --- Scrape each article ---
            for link in article_links:
                try:
                    driver.get(link)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located(
                            (By.CSS_SELECTOR, "div.row.baznashr-body, div.item-text, div.article-body")
                        )
                    )
                    soup = BeautifulSoup(driver.page_source, "html.parser")

                    title_tag = soup.find("meta", property="og:title")
                    title = title_tag["content"].strip() if title_tag else ""

                    summary_tag = soup.find("meta", property="og:description")
                    summary = summary_tag["content"].strip() if summary_tag else ""

                    published_tag = soup.find("meta", property="article:published_time")
                    published = published_tag["content"].strip() if published_tag else ""

                    # Extract body
                    body_container = (
                        soup.select_one("div.row.baznashr-body")
                        or soup.find("div", class_="item-text")
                        or soup.find("div", class_="article-body")
                    )
                    if body_container:
                        paragraphs = body_container.find_all("p")
                        body_text = "\n".join(p.get_text(strip=True) for p in paragraphs)
                    else:
                        body_text = "متن خبر پیدا نشد"

                    # Write to CSV
                    writer.writerow([title, published, summary, link, body_text])
                    print(f"[{day_str}] Saved:", title)

                except Exception as e:
                    print("خطا در پردازش لینک:", link, e)

            page += 1  # Next page

driver.quit()
print("تمام اخبار ذخیره شد ✅")

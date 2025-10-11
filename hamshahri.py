import time
import csv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from datetime import date, timedelta, datetime
import jdatetime

# ------------------- Config -------------------
BASE_URL = "https://www.hamshahrionline.ir/archive"
OUTPUT_FILE = "hamshahri_archive_new2.csv"

FROM_DATE = (1404, 6, 31)   # year, month, day
TO_DATE   = (1404, 7, 1)   # year, month, day

# ------------------- Setup Selenium -------------------
options = webdriver.ChromeOptions()
options.add_argument("--headless")  # Uncomment for headless
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--start-minimized")
options.add_argument(
    "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 15)

# ------------------- Prepare CSV -------------------
with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    # Loop through days

    # def jalali_to_days(y, m, d):
    #     # Simple incrementer in Jalali: naive, assumes month = 31 max
    #     return date(y, m, d)  # Replace with proper Jalali if needed

    start = jdatetime.date(*FROM_DATE)
    end = jdatetime.date(*TO_DATE)
    delta = timedelta(days=1)

    while start <= end:
        day = start.day
        month = start.month
        year = start.year
        page = 1
        while True:
            url = f"{BASE_URL}?pi={page}&ms=0&dy={day}&mn={month}&yr={year}"
            print(f"Processing: {url}")
            driver.get(url)
            time.sleep(3)

            try:
                news_blocks = wait.until(
                    EC.presence_of_all_elements_located(
                        (By.CSS_SELECTOR, "li.news, li.report")
                    )
                )
            except TimeoutException:
                print("No news found for this page.")
                break

            news_links = []
            for li in news_blocks:
                a_tag = li.find_element(By.CSS_SELECTOR, "div.desc h3 a, div.desc h4 a")
                href = a_tag.get_attribute("href")
                if href:
                    news_links.append(href)

            if not news_links:
                break

            for link in news_links:
                try:
                    driver.execute_script("window.open(arguments[0]);", link)
                    driver.switch_to.window(driver.window_handles[-1])
                    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))

                    # Title
                    title = driver.find_element(By.CSS_SELECTOR, "div.item-title h1 a").text.strip()

                    # Published
                    # Published
                    published = ""
                    try:
                        meta_published = driver.find_element(
                            By.CSS_SELECTOR,
                            "meta[itemprop='datePublished'][property='article:published_time']"
                        )
                        published = meta_published.get_attribute("content").strip()
                        if published:
                            if published.endswith('Z'):
                                published = published[:-1] + '+00:00'
                            dt = datetime.fromisoformat(published)
                            published = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except NoSuchElementException:
                        # Fallback: try <time> tag
                        try:
                            published = driver.find_element(By.TAG_NAME, "time").get_attribute("title").strip()
                        except NoSuchElementException:
                            published = ""

                    # Summary
                    try:
                        summary = driver.find_element(By.CSS_SELECTOR, "p.introtext").text.strip()
                    except NoSuchElementException:
                        summary = ""

                    # Body
                    try:
                        body_paras = driver.find_elements(By.CSS_SELECTOR, "div.item-body div.item-text p")
                        body = "\n".join([p.text.strip() for p in body_paras if p.text.strip()])
                    except:
                        body = ""

                    # Tags
                    tags_text = ""
                    try:
                        tag_links = driver.find_elements(By.CSS_SELECTOR, "section.box.tags ul li a")
                        tags_text = ", ".join([t.text.strip() for t in tag_links if t.text.strip()])
                    except:
                        tags_text = ""

                    writer.writerow([title, published, summary, link, body, tags_text])
                    print(f"Scraped: {title[:50]}...")

                except Exception as e:
                    print(f"Error scraping {link}: {e}")
                finally:
                    driver.close()
                    driver.switch_to.window(driver.window_handles[0])

            # Try next page (if exists)
            page += 1
            next_buttons = driver.find_elements(By.CSS_SELECTOR, "a.page-link-next")
            if not next_buttons:
                break

        start += delta

print(f"✅ Done! Check {OUTPUT_FILE}")
driver.quit()

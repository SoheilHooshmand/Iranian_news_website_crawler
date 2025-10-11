# import requests
# from urllib.parse import unquote
# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import TimeoutException, NoSuchElementException
# from webdriver_manager.chrome import ChromeDriverManager
# import csv
# import os
# import time
# import json
#
# OUTPUT_FILE = "ilna_archive_new.csv"
# WAIT_TIME = 5
# LIMIT = 10  # number of articles per API request
#
# def build_full_url(raw_rel_url: str) -> str:
#     """Decode raw ILNA relative URL to full URL."""
#     if not raw_rel_url:
#         return None
#     step1 = unquote(raw_rel_url)
#     try:
#         step2 = step1.encode("latin-1").decode("unicode-escape")
#     except UnicodeEncodeError:
#         step2 = step1
#     if not step2.startswith("/"):
#         step2 = "/" + step2
#     return "https://www.ilna.ir" + step2
#
# def setup_driver():
#     options = Options()
#     options.add_argument("--headless")
#     options.add_argument("--disable-gpu")
#     options.add_argument("--no-sandbox")
#     options.add_argument("--lang=fa")
#     return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
#
# def extract_news_fields(driver, url):
#     """Extract news data from article page."""
#     try:
#         driver.get(url)
#         WebDriverWait(driver, WAIT_TIME).until(
#             EC.presence_of_element_located((By.TAG_NAME, "body"))
#         )
#         time.sleep(1)
#     except Exception as e:
#         print(f"⚠️ Failed to open {url}: {e}")
#         return None
#
#     def safe_text(selector, by=By.CSS_SELECTOR):
#         try:
#             return driver.find_element(by, selector).text.strip()
#         except:
#             return ""
#
#     title = safe_text("h1", By.TAG_NAME)
#     # published = safe_text(".publish_time")
#     summary = safe_text(".lead span")
#
#     paragraphs = driver.find_elements(By.CSS_SELECTOR, "#echo_details p")
#     body = "\n".join([p.text.strip() for p in paragraphs if p.text.strip()])
#
#     tags_elements = driver.find_elements(By.CSS_SELECTOR, ".article_tag a.tag_item span")
#     tags = ", ".join([t.text.strip() for t in tags_elements])
#     date_published = ""
#     try:
#         script = driver.find_element(By.CSS_SELECTOR, "script[type='application/ld+json']").get_attribute("innerText")
#         data_json = json.loads(script)
#         if isinstance(data_json, list):
#             data_json = data_json[0]  # In case of multiple scripts
#         date_published = data_json.get("datePublished", "")
#     except Exception as e:
#         print(f"⚠️ Failed to parse JSON-LD for {url}: {e}")
#
#     return {"title": title, "published": date_published, "summary": summary, "link": url, "body": body, "tags": tags}
#
# def crawl_ilna_news(date_start="1404-4-14", date_end="1404-7-14"):
#     """Crawl ILNA news and save each article immediately."""
#     offset = 0
#     total_saved = 0
#     file_exists = os.path.exists(OUTPUT_FILE)
#
#     # Initialize CSV with header if new
#     if not file_exists:
#         with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
#             writer = csv.writer(f)
#             writer.writerow(["title", "published", "summary", "link", "body", "tags"])
#
#     driver = setup_driver()
#
#     while True:
#         url = "https://www.ilna.ir/newsstudios/searchajax"
#         body = {
#             "categories": [],
#             "dateEnd": date_end,
#             "dateStart": date_start,
#             "limit": str(LIMIT),
#             "matches": True,
#             "offset": str(offset),
#             "query": "",
#             "types": [],
#         }
#
#         try:
#             response = requests.post(url, json=body, timeout=15)
#             response.encoding = "utf-8"
#         except requests.RequestException as e:
#             print(f"⚠️ Network error: {e}. Retrying in 5s...")
#             time.sleep(5)
#             continue
#
#         if response.status_code != 200:
#             print(f"⚠️ Bad response ({response.status_code}). Stopping crawl.")
#             break
#
#         results = response.json().get("result", [])
#         if not results:
#             print("✅ No more results. Crawl complete.")
#             break
#
#         for result in results:
#             raw_url = result.get("url")
#             full_url = build_full_url(raw_url)
#             if not full_url:
#                 continue
#
#             print(f"Scraping: {full_url}")
#             data = extract_news_fields(driver, full_url)
#             if data:
#                 with open(OUTPUT_FILE, "a", newline="", encoding="utf-8-sig") as f:
#                     writer = csv.writer(f)
#                     writer.writerow([data["title"], data["published"], data["summary"], data["link"], data["body"], data["tags"]])
#                 total_saved += 1
#                 print(f"💾 Saved: {data['title'][:50]} (Total: {total_saved})")
#
#             time.sleep(1)
#
#         offset += LIMIT
#         time.sleep(2)
#
#     driver.quit()
#     print(f"\n🎉 Done! Total {total_saved} articles saved to {OUTPUT_FILE}")
#
# # ---------------- MAIN ----------------
# if __name__ == "__main__":
#     crawl_ilna_news()
import requests
from urllib.parse import unquote
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import csv
import os
import time
import json
from datetime import datetime
import jdatetime  # pip install jdatetime

OUTPUT_FILE = "ilna_archive_new.csv"
WAIT_TIME = 5
LIMIT = 10  # number of articles per API request

def build_full_url(raw_rel_url: str) -> str:
    """Decode raw ILNA relative URL to full URL."""
    if not raw_rel_url:
        return None
    step1 = unquote(raw_rel_url)
    try:
        step2 = step1.encode("latin-1").decode("unicode-escape")
    except UnicodeEncodeError:
        step2 = step1
    if not step2.startswith("/"):
        step2 = "/" + step2
    return "https://www.ilna.ir" + step2

def setup_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--lang=fa")
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def extract_news_fields(driver, url):
    """Extract news data from article page."""
    try:
        driver.get(url)
        WebDriverWait(driver, WAIT_TIME).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(1)
    except Exception as e:
        print(f"⚠️ Failed to open {url}: {e}")
        return None

    def safe_text(selector, by=By.CSS_SELECTOR):
        try:
            return driver.find_element(by, selector).text.strip()
        except:
            return ""

    title = safe_text("h1", By.TAG_NAME)
    # published = safe_text(".publish_time")
    summary = safe_text(".lead span")

    paragraphs = driver.find_elements(By.CSS_SELECTOR, "#echo_details p")
    body = "\n".join([p.text.strip() for p in paragraphs if p.text.strip()])

    tags_elements = driver.find_elements(By.CSS_SELECTOR, ".article_tag a.tag_item span")
    tags = ", ".join([t.text.strip() for t in tags_elements])
    date_published = ""
    try:
        script = driver.find_element(By.CSS_SELECTOR, "script[type='application/ld+json']").get_attribute("innerText")
        data_json = json.loads(script)
        if isinstance(data_json, list):
            data_json = data_json[0]  # In case of multiple scripts
        date_published = data_json.get("datePublished", "")
        if date_published:
            if date_published.endswith('Z'):
                date_published = date_published[:-1] + '+00:00'
            dt = datetime.fromisoformat(date_published)
            date_published = dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        print(f"⚠️ Failed to parse JSON-LD for {url}: {e}")

    return {"title": title, "published": date_published, "summary": summary, "link": url, "body": body, "tags": tags}

def ensure_header():
    """Ensure CSV has header without overwriting existing data."""
    header_row = ["title", "published", "summary", "link", "body", "tags"]
    expected_header = ",".join(f'"{col}"' for col in header_row)

    if not os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(header_row)
        return

    # Check if file has header
    try:
        with open(OUTPUT_FILE, "r", encoding="utf-8-sig") as f:
            first_line = f.readline().strip()
        if first_line != expected_header:
            # Backup existing data and rewrite with header
            import shutil
            backup_file = OUTPUT_FILE + ".backup"
            shutil.move(OUTPUT_FILE, backup_file)
            with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(header_row)
            with open(backup_file, "r", encoding="utf-8-sig") as src, open(OUTPUT_FILE, "a", newline="", encoding="utf-8-sig") as dst:
                for line in src:
                    dst.write(line)
            os.remove(backup_file)
    except Exception as e:
        print(f"⚠️ Error checking header: {e}. Assuming needs header.")
        # Fallback: rewrite with header (may lose data, but rare)

def crawl_ilna_news(date_start="1404-4-14", date_end="1404-7-14"):
    """Crawl ILNA news day by day to ensure full coverage."""
    total_saved = 0

    # Ensure header without overwriting data
    ensure_header()

    # Parse start and end dates
    start_parts = list(map(int, date_start.split('-')))
    end_parts = list(map(int, date_end.split('-')))
    start_date = jdatetime.date(*start_parts)
    end_date = jdatetime.date(*end_parts)
    delta = jdatetime.timedelta(days=1)

    driver = setup_driver()

    current_date = start_date
    while current_date <= end_date:
        day_str = current_date.strftime('%Y-%m-%d')
        print(f"\n🔄 Processing date: {day_str}")
        offset = 0

        while True:
            url = "https://www.ilna.ir/newsstudios/searchajax"
            body = {
                "categories": [],
                "dateEnd": day_str,
                "dateStart": day_str,
                "limit": str(LIMIT),
                "matches": True,
                "offset": str(offset),
                "query": "",
                "types": [],
            }

            try:
                response = requests.post(url, json=body, timeout=15)
                response.encoding = "utf-8"
            except requests.RequestException as e:
                print(f"⚠️ Network error: {e}. Retrying in 5s...")
                time.sleep(5)
                continue

            if response.status_code != 200:
                print(f"⚠️ Bad response ({response.status_code}). Skipping date.")
                break

            results = response.json().get("result", [])
            if not results:
                print(f"✅ No more results for {day_str}.")
                break

            for result in results:
                raw_url = result.get("url")
                full_url = build_full_url(raw_url)
                if not full_url:
                    continue

                print(f"Scraping: {full_url}")
                data = extract_news_fields(driver, full_url)
                if data:
                    with open(OUTPUT_FILE, "a", newline="", encoding="utf-8-sig") as f:
                        writer = csv.writer(f)
                        writer.writerow([data["title"], data["published"], data["summary"], data["link"], data["body"], data["tags"]])
                    total_saved += 1
                    print(f"💾 Saved: {data['title'][:50]} (Total: {total_saved})")

                # time.sleep(1)

            offset += LIMIT
            # time.sleep(2)

        current_date += delta

    driver.quit()
    print(f"\n🎉 Done! Total {total_saved} articles saved to {OUTPUT_FILE}")

# ---------------- MAIN ----------------
if __name__ == "__main__":
    crawl_ilna_news()
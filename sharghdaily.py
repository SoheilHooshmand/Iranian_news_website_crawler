import requests
from urllib.parse import unquote
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import csv
import os
import time
import json
from datetime import datetime

OUTPUT_FILE = "sharghdaily_archive_new.csv"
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
    return "https://www.sharghdaily.com" + step2

def setup_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--lang=fa")
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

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
#     # ✅ Keep these as before
#     title = safe_text("h1", By.TAG_NAME)
#     date_published = ""
#     try:
#         script = driver.find_element(By.CSS_SELECTOR, "script[type='application/ld+json']").get_attribute("innerText")
#         data_json = json.loads(script)
#         if isinstance(data_json, list):
#             data_json = data_json[0]
#         date_published = data_json.get("datePublished", "")
#     except Exception as e:
#         print(f"⚠️ Failed to parse JSON-LD for {url}: {e}")
#
#     # ✅ Update summary
#     # In your provided HTML, summary is inside:  <p class="lead">...</p>
#     summary = safe_text("p.lead")
#
#     # ✅ Update body
#     # The article paragraphs are under: <div id="echo_detail"> ... <p> ... </p> ... </div>
#     paragraphs = driver.find_elements(By.CSS_SELECTOR, "#echo_detail p")
#     body = "\n".join([p.text.strip() for p in paragraphs if p.text.strip()])
#
#     # ✅ Update tags
#     # Tags are inside: <div class="article_tag"> <a>...</a> <a>...</a> </div>
#     tags_elements = driver.find_elements(By.CSS_SELECTOR, ".article_tag a")
#     tags = ", ".join([t.text.strip() for t in tags_elements if t.text.strip()])
#
#     return {
#         "title": title,
#         "published": date_published,
#         "summary": summary,
#         "link": url,
#         "body": body,
#         "tags": tags,
#     }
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

    # ✅ Title
    title = safe_text("h1", By.TAG_NAME)

    # ✅ Date published
    date_published = ""
    try:
        script = driver.find_element(
            By.CSS_SELECTOR, "script[type='application/ld+json']"
        ).get_attribute("innerText")
        data_json = json.loads(script)
        if isinstance(data_json, list):
            data_json = data_json[0]
        date_published = data_json.get("datePublished", "")

        # --- Convert ISO format → "YYYY-MM-DD HH:MM:SS"
        if date_published:
            try:
                # Handles formats like "2025-10-07T06:00:00Z" or "2025-10-07T06:00:00+00:00"
                dt = datetime.fromisoformat(date_published.replace("Z", "+00:00"))
                date_published = dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                # fallback for unexpected formats
                date_published = date_published.replace("T", " ").replace("Z", "")
    except Exception as e:
        print(f"⚠️ Failed to parse JSON-LD for {url}: {e}")

    # ✅ Summary
    summary = safe_text("p.lead")

    # ✅ Body
    paragraphs = driver.find_elements(By.CSS_SELECTOR, "#echo_detail p")
    body = "\n".join([p.text.strip() for p in paragraphs if p.text.strip()])

    # ✅ Tags
    tags_elements = driver.find_elements(By.CSS_SELECTOR, ".article_tag a")
    tags = ", ".join([t.text.strip() for t in tags_elements if t.text.strip()])

    return {
        "title": title,
        "published": date_published,
        "summary": summary,
        "link": url,
        "body": body,
        "tags": tags,
    }

def crawl_shargh_news(date_start="1404-4-15", date_end="1404-7-15"):
    """Crawl ILNA news and save each article immediately."""
    offset = 0
    total_saved = 0
    file_exists = os.path.exists(OUTPUT_FILE)

    # Initialize CSV with header if new
    if not file_exists:
        with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    driver = setup_driver()

    while True:
        url = "https://www.sharghdaily.com/newsstudios/searchajax"
        body = {
            "categories": [],
            "dateEnd": date_end,
            "dateStart": date_start,
            "limit": str(LIMIT),
            "matches": False,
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
            print(f"⚠️ Bad response ({response.status_code}). Stopping crawl.")
            break

        results = response.json().get("result", [])
        if not results:
            print("✅ No more results. Crawl complete.")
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

            time.sleep(1)

        offset += LIMIT
        time.sleep(2)

    driver.quit()
    print(f"\n🎉 Done! Total {total_saved} articles saved to {OUTPUT_FILE}")

# ---------------- MAIN ----------------
if __name__ == "__main__":
    crawl_shargh_news()

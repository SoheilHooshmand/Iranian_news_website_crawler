import time
import csv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# ------------------- Config -------------------
BASE_URL = "https://www.entekhab.ir/fa/archive"
OUTPUT_FILE = "entekhab_archive.csv"

FROM_DATE = "1404/04/09"
TO_DATE = "1404/07/09"
RESULTS_PER_PAGE = 20
MAX_PAGES = 727  # Limit pages to avoid infinite loop

# Service, section, category (-1 means all)
SERVICE_ID = -1
SEC_ID = -1
CAT_ID = -1

# ------------------- Setup Selenium -------------------
options = webdriver.ChromeOptions()
options.add_argument("--headless")  # Uncomment to run headless
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--start-minimized")
options.add_argument(
    "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
driver = webdriver.Chrome(options=options)
# driver.maximize_window()
wait = WebDriverWait(driver, 15)

# ------------------- Prepare CSV -------------------
with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body"])

    for page in range(1, MAX_PAGES + 1):
        url = (
            f"{BASE_URL}?service_id={SERVICE_ID}&sec_id={SEC_ID}&cat_id={CAT_ID}"
            f"&rpp={RESULTS_PER_PAGE}&from_date={FROM_DATE}&to_date={TO_DATE}&p={page}"
        )
        print(f"Processing page {page}: {url}")
        driver.get(url)
        time.sleep(3)  # Wait for JS/AJAX content

        try:
            news_blocks = wait.until(
                EC.presence_of_all_elements_located(
                    (By.CSS_SELECTOR, ".archive_content .linear_news a.title5")
                )
            )
        except TimeoutException:
            print("No news found on this page. Ending scrape.")
            break

        news_links = [a.get_attribute("href") for a in news_blocks if a.get_attribute("href")]
        if not news_links:
            print("No links found. Ending scrape.")
            break

        for link in news_links:
            try:
                driver.execute_script("window.open(arguments[0]);", link)
                driver.switch_to.window(driver.window_handles[1])
                wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))

                # Extract fields
                title = driver.find_element(By.TAG_NAME, "h1").text.strip() if driver.find_elements(By.TAG_NAME, "h1") else ""
                # published = driver.find_element(By.CLASS_NAME, "date").text.strip() if driver.find_elements(By.CLASS_NAME, "date") else ""
                published = ""
                try:
                    meta_published = driver.find_element(By.CSS_SELECTOR, "meta[property='article:published_time']")
                    published = meta_published.get_attribute("content").strip()
                except NoSuchElementException:
                    # fallback to old method if meta not found
                    if driver.find_elements(By.CLASS_NAME, "date"):
                        published = driver.find_element(By.CLASS_NAME, "date").text.strip()

                # Summary fallback
                try:
                    summary = driver.find_element(By.CSS_SELECTOR, "meta[name='description']").get_attribute("content")
                except:
                    summary = driver.find_element(By.CSS_SELECTOR, ".body p:first-child").text.strip() if driver.find_elements(By.CSS_SELECTOR, ".body p") else ""

                # Body
                paragraphs = driver.find_elements(By.CSS_SELECTOR, ".body p")
                body = "\n".join([p.text.strip() for p in paragraphs if p.text.strip()])

                # Tags
                # Tags (wait for them to load)
                # Tags
                # tags_text = ""
                # try:
                #     # Wait until the tags container exists AND has at least one link
                #     tags_container = WebDriverWait(driver, 10).until(
                #         EC.presence_of_element_located((By.CSS_SELECTOR, "div.tags_container"))
                #     )
                #     tags_items = tags_container.find_elements(By.CSS_SELECTOR, "a.tags_item")
                #     # Only include non-empty text
                #     tags_text = ", ".join(
                #         [t.get_attribute("title").strip() or t.text.strip() for t in tags_items if t.text.strip()])
                # except TimeoutException:
                #     tags_text = ""

                writer.writerow([title, published, summary, link, body])
                print(f"Scraped: {title[:50]}...")

            except Exception as e:
                print(f"Error scraping {link}: {e}")
            finally:
                if len(driver.window_handles) > 1:
                    driver.close()
                    driver.switch_to.window(driver.window_handles[0])
                time.sleep(1)  # Rate limit

        # Optional: stop if fewer results than `RESULTS_PER_PAGE` (no more pages)
        if len(news_links) < RESULTS_PER_PAGE:
            print("Fewer results than expected—likely last page. Stopping.")
            break

print(f"✅ Done! Check {OUTPUT_FILE} for results.")
driver.quit()

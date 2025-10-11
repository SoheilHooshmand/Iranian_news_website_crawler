import csv
import time
import jdatetime   # تقویم جلالی
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "https://www.mehrnews.com/"

# ---------------- تنظیمات ----------------
START_DATE = jdatetime.date(1404, 4, 3)   # تاریخ شروع (شمسی)
END_DATE   = jdatetime.date(1404, 7, 3)   # تاریخ پایان (شمسی) - مثال

driver = webdriver.Chrome()
driver.maximize_window()

with open("mehr_archive1.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body", "tags"])  # Tags column included

    day = START_DATE
    while day <= END_DATE:
        date_str = day.strftime("%Y-%m-%d")  # 1403-06-01
        print(f"=== Crawling {date_str} ===")
        page = 1
        while True:
            url = f"{BASE}/archive?tp=0&date={date_str}&pi={page}"
            driver.get(url)
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.desc"))
                )
            except:
                # هیچ خبری برای این روز
                break

            articles = driver.find_elements(By.CSS_SELECTOR, "div.desc")
            if not articles:
                break

            for art in articles:
                try:
                    a_tag = art.find_element(By.CSS_SELECTOR, "h3 a")
                    title = a_tag.text.strip()
                    link = a_tag.get_attribute("href")
                    summary = art.find_element(By.CSS_SELECTOR, "p").text.strip()
                    published = art.find_element(By.CSS_SELECTOR, "time a").text.strip()
                except:
                    continue

                # بدنه‌ی خبر و برچسب‌ها
                driver.execute_script("window.open('');")
                driver.switch_to.window(driver.window_handles[1])
                driver.get(link)
                try:
                    WebDriverWait(driver, 15).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div.item-text, div.article-body"))
                    )
                    body_elem = driver.find_element(By.CSS_SELECTOR, "div.item-text, div.article-body")
                    body = body_elem.text.strip()

                    # استخراج برچسب‌ها با سلکتور اصلاح‌شده
                    try:
                        tags_elem = driver.find_elements(By.CSS_SELECTOR, "section.box.tags a")
                        tags = [tag.text.strip() for tag in tags_elem]
                        tags = ", ".join(tags) if tags else ""
                    except:
                        tags = ""
                except:
                    body = ""
                    tags = ""
                driver.close()
                driver.switch_to.window(driver.window_handles[0])

                writer.writerow([title, published, summary, link, body, tags])
                print(f"Saved ({date_str}): {title}")

            # بررسی صفحه بعد
            try:
                driver.find_element(By.CSS_SELECTOR, "a.page-link[aria-label='بعدی']")
                page += 1
                time.sleep(1)
            except:
                break
        # روز بعد
        day += jdatetime.timedelta(days=1)

driver.quit()
print("DONE.")
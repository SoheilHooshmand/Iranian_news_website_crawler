import csv
import time
import jdatetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from persiantools import digits

BASE = "https://www.aryanews.com"

START_DATE = jdatetime.date(1404, 4, 9)   # شروع
END_DATE   = jdatetime.date(1404, 7, 9)   # پایان

options = webdriver.ChromeOptions()
# options.add_argument("--headless")
driver = webdriver.Chrome(options=options)
# driver.maximize_window()

def normalize_published(text):
    """
    نمونه ورودی: '۹ مهر ۱۴۰۴ - ۱۰:۰۰:۵۳ ق.ظ'
    خروجی: '1404-07-09:10:00:53' (شمسی)
    """
    text = digits.fa_to_en(text.strip())

    # جدا کردن تاریخ و زمان
    date_part, time_part = text.split(" - ")

    # ---- تاریخ ----
    day, month_name, year = date_part.split()
    months = {
        "فروردین": 1, "اردیبهشت": 2, "خرداد": 3, "تیر": 4,
        "مرداد": 5, "شهریور": 6, "مهر": 7, "آبان": 8,
        "آذر": 9, "دی": 10, "بهمن": 11, "اسفند": 12
    }
    y, m, d = int(year), months[month_name], int(day)

    # ---- زمان ----
    # ورودی: "۱۰:۰۰:۵۳ ق.ظ" یا "۰۸:۴۲:۱۰ ب.ظ"
    parts = time_part.split()
    clock = parts[0]         # "۱۰:۰۰:۵۳"
    ampm = parts[1] if len(parts) > 1 else "ق.ظ"  # پیش‌فرض صبح

    hh, mm, ss = map(int, clock.split(":"))

    if "ب.ظ" in ampm and hh != 12:  # PM
        hh += 12
    if "ق.ظ" in ampm and hh == 12:  # Midnight case
        hh = 0

    jd = jdatetime.datetime(y, m, d, hh, mm, ss)
    return jd.strftime("%Y-%m-%d:%H:%M:%S")


with open("aryanews_archive.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body"])

    day = START_DATE
    while day <= END_DATE:
        yr, mn, dy = day.year, day.month, day.day
        print(f"📅 Crawling {yr}-{mn:02d}-{dy:02d}")

        page = 1
        while True:
            url = f"{BASE}/fa/NewsArchive/همه-اخبار?fromdate={yr}/{mn}/{dy}&todate={yr}/{mn}/{dy}&pi={page}"
            driver.get(url)
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "tr.rgRow, tr.rgAltRow"))
                )
            except:
                break

            rows = driver.find_elements(By.CSS_SELECTOR, "tr.rgRow, tr.rgAltRow")
            if not rows:
                break

            for row in rows:
                try:
                    a_tag = row.find_element(By.CSS_SELECTOR, ".media-heading a")
                    title = a_tag.text.strip()
                    link = a_tag.get_attribute("href")

                    published_raw = row.find_element(By.CSS_SELECTOR, ".date-created").text.strip()
                    published = normalize_published(published_raw)

                    # summary = same as title (no summary in archive)
                    summary = title

                    # باز کردن صفحه خبر
                    driver.execute_script("window.open('');")
                    driver.switch_to.window(driver.window_handles[1])
                    driver.get(link)
                    try:
                        WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "div.main-news"))
                        )
                        body_elem = driver.find_element(By.CSS_SELECTOR, "div.main-news")
                        body = body_elem.text.strip()
                    except:
                        body = ""
                    driver.close()
                    driver.switch_to.window(driver.window_handles[0])

                    writer.writerow([title, published, summary, link, body])
                    print(f"✅ Saved: {title[:50]}... {published}")
                except Exception as e:
                    print(f"⚠️ Error: {e}")
                    continue

            # صفحه بعد
            try:
                driver.find_element(By.LINK_TEXT, str(page + 1))
                page += 1
                time.sleep(1)
            except:
                break

        day += jdatetime.timedelta(days=1)

driver.quit()
print("🎉 Done. File saved: aryanews_archive.csv")

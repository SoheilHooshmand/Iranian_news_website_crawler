import csv
import time
import jdatetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "https://www.mashreghnews.ir"

# ---------------- تنظیمات ----------------
START_DATE = jdatetime.date(1404, 4, 9)   # تاریخ شروع (شمسی)
END_DATE   = jdatetime.date(1404, 7, 9)   # تاریخ پایان (شمسی)

driver = webdriver.Chrome()
# driver.maximize_window()

with open("mashregh_archive1.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    day = START_DATE
    while day <= END_DATE:
        yr, mn, dy = day.year, day.month, day.day
        date_str = day.strftime("%Y-%m-%d")
        print(f"=== Crawling {date_str} ===")

        page = 1
        while True:
            url = f"{BASE}/archive?pi={page}&ms=0&dy={dy}&mn={mn}&yr={yr}"
            driver.get(url)
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.desc"))
                )
            except:
                break

            articles = driver.find_elements(By.CSS_SELECTOR, "div.desc")
            if not articles:
                break

            for art in articles:
                try:
                    a_tag = art.find_element(By.CSS_SELECTOR, "h3 a")
                    title = a_tag.text.strip()
                    link = a_tag.get_attribute("href")
                    summary = ""
                    try:
                        summary = art.find_element(By.CSS_SELECTOR, "p").text.strip()
                    except:
                        pass

                    # تاریخ و زمان انتشار
                    published_raw = art.find_element(By.CSS_SELECTOR, "time a").get_attribute("title")
                    # مثل: "دوشنبه ۹ تیر ۱۴۰۴ - ۲۳:۴۵"
                    parts = published_raw.split(" - ")
                    date_part, time_part = parts[0], parts[1]

                    # نگاشت ماه‌های فارسی به عدد
                    months_map = {
                        "فروردین": 1, "اردیبهشت": 2, "خرداد": 3, "تیر": 4,
                        "مرداد": 5, "شهریور": 6, "مهر": 7, "آبان": 8,
                        "آذر": 9, "دی": 10, "بهمن": 11, "اسفند": 12
                    }

                    day_j = int(date_part.split()[1])
                    month_j = months_map[date_part.split()[2]]
                    year_j = int(date_part.split()[3])

                    hh, mm = time_part.split(":")
                    jd = jdatetime.datetime(year_j, month_j, day_j, int(hh), int(mm), 0)

                    # فرمت شمسی نهایی
                    published = jd.strftime("%Y-%m-%d:%H:%M:%S")

                except Exception as e:
                    print("⚠️ Skipped article:", e)
                    continue

                # باز کردن صفحه خبر
                driver.execute_script("window.open('');")
                driver.switch_to.window(driver.window_handles[1])
                driver.get(link)
                try:
                    WebDriverWait(driver, 15).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div.item-text"))
                    )
                    body_elem = driver.find_element(By.CSS_SELECTOR, "div.item-text")
                    body = body_elem.text.strip()

                    # برچسب‌ها
                    try:
                        tag_elems = driver.find_elements(
                            By.CSS_SELECTOR,
                            "section.box.tags.clean.list-clean.list-inline.header-inline.header-clean.negative-margin.bg-graylight a"
                        )
                        tags = ", ".join([t.text.strip() for t in tag_elems])
                    except:
                        tags = ""
                except:
                    body, tags = "", ""
                driver.close()
                driver.switch_to.window(driver.window_handles[0])

                writer.writerow([title, published, summary, link, body, tags])
                print(f"Saved: {title} ({published})")

            # صفحه بعد
            try:
                driver.find_element(By.CSS_SELECTOR, "a.page-link[aria-label='بعدی']")
                page += 1
                time.sleep(1)
            except:
                break

        day += jdatetime.timedelta(days=1)

driver.quit()
print("DONE.")

import csv
from datetime import timedelta
from urllib.parse import urljoin
from persiantools.jdatetime import JalaliDate
from persiantools import digits
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from selenium.common.exceptions import InvalidArgumentException

BASE = "https://www.tasnimnews.com"

# ---- define Jalali start & end ----
START_DATE = JalaliDate(1404, 1, 1)
END_DATE = JalaliDate(1404, 6, 31)

# Initialize Chrome WebDriver
options = webdriver.ChromeOptions()
options.add_argument('--headless')  # Uncomment for headless mode
driver = webdriver.Chrome(options=options)

visited_links = set()
MONTH_MAP = {
    "فروردین": 1, "اردیبهشت": 2, "خرداد": 3,
    "تیر": 4, "مرداد": 5, "شهریور": 6,
    "مهر": 7, "آبان": 8, "آذر": 9,
    "دی": 10, "بهمن": 11, "اسفند": 12
}

def jalali_to_gregorian(jy, jm, jd):
    """
    Convert Jalali date to Gregorian date.
    """
    jy += 1595
    days = -355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
    if (jm < 7):
        days += (jm - 1) * 31
    else:
        days += ((jm - 7) * 30) + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if (days > 36524):
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
    if (days >= 365):
        days += 1
        gy += 4 * (days // 1461)
        days %= 1461
    if (days > 365):
        gy += ((days - 1) // 365)
        days = (days - 1) % 365
    gd = days + 1
    if ((gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)):
        kab = 29
    else:
        kab = 28
    sal_a = [0, 31, kab, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 0
    while (gm < 13 and gd > sal_a[gm]):
        gd -= sal_a[gm]
        gm += 1
    return gy, gm, gd
# MONTH_MAP = {
#     "فروردین": 1, "اردیبهشت": 2, "خرداد": 3,
#     "تیر": 4, "مرداد": 5, "شهریور": 6,
#     "مهر": 7, "آبان": 8, "آذر": 9,
#     "دی": 10, "بهمن": 11, "اسفند": 12,
# }
# def normalize_published(text):
#     # Convert Persian digits and format → 1404-07-05 13:37:00
#     text = digits.fa_to_en(text)
#     try:
#         date_part, time_part = text.split("-")
#         date_part, time_part = date_part.strip(), time_part.strip()
#         day_str, month_name, year_str = date_part.split()
#         day, year = int(day_str), int(year_str)
#         month = MONTH_MAP.get(month_name, 0)
#         hour, minute = time_part.split(":")
#         return f"{year:04d}-{month:02d}-{day:02d} {hour:02s}:{minute:02s}:00"
#     except:
#         return ""
def normalize_published(text):
    # Convert Persian digits and format → 2025-09-28 13:37:00 (Gregorian)
    text = digits.fa_to_en(text)
    try:
        date_part, time_part = text.split("-")
        date_part, time_part = date_part.strip(), time_part.strip()
        day_str, month_name, year_str = date_part.split()
        day, year = int(day_str), int(year_str)
        print(month_name)
        if 'شهريور' in month_name:
            month = 6
        else:
            month = MONTH_MAP.get(month_name, 0)
        print(day, month, year)
        if month == 0:
            return ""
        hour, minute = time_part.split(":")
        hour, minute = int(hour), int(minute)
        # Convert to Gregorian
        print(year, month, day, hour, minute)
        gy, gm, gd = jalali_to_gregorian(year, month, day)
        result = f"{gy:04d}-{gm:02d}-{gd:02d} {hour:02d}:{minute:02d}:00"
        print(result)
        return result
    except Exception as er:
        print(er)
        return ""

# Open CSV file for writing
with open("tasnim_archive_new.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    current = START_DATE
    while current <= END_DATE:
        # Format Jalali date with Persian digits
        day_str = current.strftime("%Y-%m-%d")      # 1404/04/05
        day_str_fa = digits.en_to_fa(day_str)       # ۱۴۰۴/۰۴/۰۵

        print(f"===> Crawling {day_str_fa}")
        # url = f"{BASE}/fa/archive?service=-1&sub=-1&rpp=100&date={day_str_fa}"
        for page in range(1, 6):
            url = f"{BASE}/fa/Archive/{page}/datetime/{day_str_fa}"
            print(url)


            try:
                driver.get(url)
                WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "article.list-item"))
                )
            except:
                print("   No news on this day.")
                current += timedelta(days=1)
                continue

            soup = BeautifulSoup(driver.page_source, "html.parser")

            # Extract and convert relative URLs to absolute
            links = []
            for a in soup.select("article.list-item a[href*='/fa/news/']"):
                href = a.get("href")
                if href and href.startswith("/fa/news/"):
                    absolute_url = urljoin(BASE, href)
                    links.append(absolute_url)
                else:
                    print(f"   Skipping invalid href: {href}")

            # print(f"   Found {len(links)} links")

            for link in links:
                if link in visited_links:
                    print(f"   Skipping already visited: {link}")
                    continue
                visited_links.add(link)

                try:
                    driver.get(link)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "h1.title"))
                    )
                    inner = BeautifulSoup(driver.page_source, "html.parser")

                    title = inner.select_one("h1.title")
                    title = title.get_text(strip=True) if title else ""

                    summary_tag = inner.select_one("h3.lead") or inner.select_one("div.subtitle h2 strong")
                    summary = summary_tag.get_text(strip=True) if summary_tag else ""

                    time_elem = inner.select_one("ul.list-inline.details li.time")
                    published = normalize_published(time_elem.get_text(strip=True)) if time_elem else ""



                    body_parts = inner.select("div.story p")
                    body = "\n".join(p.get_text(strip=True) for p in body_parts)

                    tags = ", ".join(t.get_text(strip=True) for t in inner.select("ul.smart-keyword li a"))

                    writer.writerow([title, published, summary, link, body, tags])
                    print(f"   Saved: {title[:60]} : {published}")
                except InvalidArgumentException as e:
                    print(f"   Error: Invalid URL {link} - {e}")
                    continue
                except Exception as e:
                    print(f"   Error processing {link}: {e}")
                    continue

        current += timedelta(days=1)

driver.quit()
print("✅ Finished all days.")

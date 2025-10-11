# import csv
# from datetime import timedelta
# from persiantools.jdatetime import JalaliDate
# from persiantools import digits
# from urllib.parse import urljoin
# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from bs4 import BeautifulSoup
#
# BASE = "https://www.isna.ir"
#
# START_DATE = JalaliDate(1404, 5, 16)
# END_DATE = JalaliDate(1404, 5, 17)
#
# options = webdriver.ChromeOptions()
# options.add_argument('--headless')
# driver = webdriver.Chrome(options=options)
#
# visited_links = set()
#
# def jalali_to_gregorian(jy, jm, jd):
#     """
#     Convert Jalali date to Gregorian date.
#     """
#     jy += 1595
#     days = -355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
#     if (jm < 7):
#         days += (jm - 1) * 31
#     else:
#         days += ((jm - 7) * 30) + 186
#     gy = 400 * (days // 146097)
#     days %= 146097
#     if (days > 36524):
#         days -= 1
#         gy += 100 * (days // 36524)
#         days %= 36524
#     if (days >= 365):
#         days += 1
#         gy += 4 * (days // 1461)
#         days %= 1461
#     if (days > 365):
#         gy += ((days - 1) // 365)
#         days = (days - 1) % 365
#     gd = days + 1
#     if ((gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)):
#         kab = 29
#     else:
#         kab = 28
#     sal_a = [0, 31, kab, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
#     gm = 0
#     while (gm < 13 and gd > sal_a[gm]):
#         gd -= sal_a[gm]
#         gm += 1
#     return gy, gm, gd
#
# def normalize_published_jalali(text):
#     """
#     Convert ISNA 'Published' date string to Gregorian YYYY-MM-DD HH:MM:SS
#     Examples:
#       'پنجشنبه 5 تیر 1404 - 23:57'  → '2025-07-05 23:57:00'
#       'پنجشنبه 5 تیر 1404 - 2357'   → '2025-07-05 23:57:00'
#     """
#     if not text:
#         return ""
#
#     text = text.replace("Published", "").strip()
#     text = digits.fa_to_en(text)  # convert Persian digits → English
#
#     parts = text.split()
#     # Expected: [weekday, day, month, year, '-', HHMM/HH:MM]
#     if len(parts) < 6:
#         return text
#
#     day = int(parts[1])
#     month_name = parts[2]
#     year = int(parts[3])
#     hm = parts[5]
#
#     month_map = {
#         "فروردین": 1, "اردیبهشت": 2, "خرداد": 3,
#         "تیر": 4, "مرداد": 5, "شهریور": 6,
#         "مهر": 7, "آبان": 8, "آذر": 9,
#         "دی": 10, "بهمن": 11, "اسفند": 12,
#     }
#     month = month_map.get(month_name, 0)
#     if month == 0:
#         return text
#
#     # Fix time format: handle both 23:57 and 2357
#     if ":" in hm:
#         h, m = hm.split(":")
#     else:
#         h, m = hm[:2], hm[2:]
#
#     try:
#         # Convert to Gregorian
#         gy, gm, gd = jalali_to_gregorian(year, month, day)
#         return f"{gy:04d}-{gm:02d}-{gd:02d} {h}:{m}:00"
#     except:
#         return text
#
#
#
# with open("isna_archive_new.csv", "w", newline="", encoding="utf-8") as f:
#     writer = csv.writer(f)
#     writer.writerow(["title", "published", "summary", "link", "body", "tags"])
#
#     current = START_DATE
#     while current <= END_DATE:
#         day_str = current.strftime("%Y-%m-%d")   # 1404-07-05
#         day_str_fa = digits.en_to_fa(day_str)    # ۱۴۰۴-۰۷-۰۵
#         url = f"{BASE}/page/archive.xhtml?date={day_str_fa}"
#
#         print(f"===> Crawling {day_str_fa}")
#         try:
#             driver.get(url)
#             WebDriverWait(driver, 10).until(
#                 EC.presence_of_all_elements_located((By.CSS_SELECTOR, "li.received, li.trans, li.coverage"))
#             )
#         except:
#             print("   No news on this day.")
#             current += timedelta(days=1)
#             continue
#
#         soup = BeautifulSoup(driver.page_source, "html.parser")
#         items = soup.select("div.items ul li")
#
#         print(f"   Found {len(items)} news items")
#
#         for li in items:
#             a = li.select_one("h3 a")
#             if not a:
#                 continue
#             link = urljoin(BASE, a.get("href"))
#             title = a.get_text(strip=True)
#             summary = li.select_one("p")
#             summary = summary.get_text(strip=True) if summary else ""
#             time_tag = li.select_one("time a")
#             published = normalize_published_jalali(time_tag.get("title")) if time_tag else ""
#
#             if link in visited_links:
#                 continue
#             visited_links.add(link)
#
#             try:
#                 driver.get(link)
#                 WebDriverWait(driver, 10).until(
#                     EC.presence_of_element_located((By.CSS_SELECTOR, "h1.first-title"))
#                 )
#                 inner = BeautifulSoup(driver.page_source, "html.parser")
#
#                 # Article details
#                 article_title = inner.select_one("h1.first-title")
#                 article_title = article_title.get_text(strip=True) if article_title else title
#
#                 article_summary = inner.select_one("p.summary")
#                 article_summary = article_summary.get_text(strip=True) if article_summary else summary
#
#                 body_parts = inner.select("div.item-text p")
#                 body = "\n".join(p.get_text(strip=True) for p in body_parts)
#
#                 tags = ", ".join(t.get_text(strip=True) for t in inner.select("footer.tags ul li a"))
#
#                 writer.writerow([article_title, published, article_summary, link, body, tags])
#                 print(f"   Saved: {article_title[:60]}")
#
#             except Exception as e:
#                 print(f"   Error processing {link}: {e}")
#                 continue
#
#         current += timedelta(days=1)
#
# driver.quit()
# print("✅ Finished ISNA crawl")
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
options.add_argument('--headless')
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
driver = webdriver.Chrome(options=options)

visited_links = set()


def jalali_to_gregorian(jy, jm, jd):
    """Convert Jalali date to Gregorian date."""
    jy += 1595
    days = -355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
    if jm < 7:
        days += (jm - 1) * 31
    else:
        days += ((jm - 7) * 30) + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
    if days >= 365:
        days += 1
        gy += 4 * (days // 1461)
        days %= 1461
    if days > 365:
        gy += ((days - 1) // 365)
        days = (days - 1) % 365
    gd = days + 1
    if (gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0):
        kab = 29
    else:
        kab = 28
    sal_a = [0, 31, kab, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 0
    while gm < 13 and gd > sal_a[gm]:
        gd -= sal_a[gm]
        gm += 1
    return gy, gm, gd


def normalize_published_jalali(text):
    """Convert ISNA 'Published' Jalali date string → Gregorian."""
    if not text:
        return ""
    text = text.replace("Published", "").strip()
    text = digits.fa_to_en(text)
    parts = text.split()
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
    if month == 0:
        return text
    if ":" in hm:
        h, m = hm.split(":")
    else:
        h, m = hm[:2], hm[2:]
    try:
        gy, gm, gd = jalali_to_gregorian(year, month, day)
        gdate = f"{gy:04d}-{gm:02d}-{gd:02d} {h}:{m}:00"
        return gdate, JalaliDate(year, month, day)
        # return f"{gy:04d}-{gm:02d}-{gd:02d} {h}:{m}:00"
    except:
        return text, None


with open("isna_archive_new1.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    current = START_DATE
    while current <= END_DATE:
        dy = current.day
        mn = current.month
        yr = current.year
        stop_pagination = False

        print(f"\n📅 Crawling {yr}/{mn}/{dy}...")

        for page in range(1, 101):  # crawl 100 pages max
            if stop_pagination:
                break
            url = f"{BASE}/page/archive.xhtml?mn={mn}&wide=0&dy={dy}&ms=0&pi={page}&yr={yr}"

            print(f"   → Page {page}: {url}")
            try:
                driver.get(url)
                WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "li.received, li.trans, li.coverage"))
                )
            except:
                print("      ⚠️ No more news or timeout.")
                break

            soup = BeautifulSoup(driver.page_source, "html.parser")
            items = soup.select("div.items ul li")
            if not items:
                print("      ⚠️ No items found — stopping pagination.")
                break

            for li in items:
                a = li.select_one("h3 a")
                if not a:
                    continue
                link = urljoin(BASE, a.get("href"))
                if link in visited_links:
                    continue
                visited_links.add(link)

                title = a.get_text(strip=True)
                summary = li.select_one("p")
                summary = summary.get_text(strip=True) if summary else ""
                time_tag = li.select_one("time a")
                published, published_jalali = normalize_published_jalali(time_tag.get("title")) if time_tag else ""
                if published_jalali and published_jalali < current:
                    print(f"      ⏹ Found article from {published_jalali} — stopping pagination for this day.")
                    stop_pagination = True
                    break

                try:
                    driver.get(link)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "h1.first-title"))
                    )
                    inner = BeautifulSoup(driver.page_source, "html.parser")

                    article_title = inner.select_one("h1.first-title")
                    article_title = article_title.get_text(strip=True) if article_title else title

                    article_summary = inner.select_one("p.summary")
                    article_summary = article_summary.get_text(strip=True) if article_summary else summary

                    body_parts = inner.select("div.item-text p")
                    body = "\n".join(p.get_text(strip=True) for p in body_parts)

                    tags = ", ".join(t.get_text(strip=True) for t in inner.select("footer.tags ul li a"))

                    writer.writerow([article_title, published, article_summary, link, body, tags])
                    print(f"      ✅ Saved: {article_title[:60]}")

                except Exception as e:
                    print(f"      ❌ Error processing {link}: {e}")
                    continue

        current += timedelta(days=1)

driver.quit()
print("\n✅ Finished ISNA crawl")

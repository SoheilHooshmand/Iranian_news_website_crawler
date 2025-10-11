import csv
import time
from datetime import timedelta
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from bs4 import BeautifulSoup
from persiantools.jdatetime import JalaliDate, JalaliDateTime
from persiantools import digits

BASE = "https://www.khabaronline.ir"

START_DATE = JalaliDate(1404, 4, 7)
END_DATE = JalaliDate(1404, 7, 7)

options = webdriver.ChromeOptions()
options.add_argument("--headless")
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
driver = webdriver.Chrome(options=options)

visited_links = set()

def normalize_datetime(text):
    """
    Convert Jalali datetime like '۱۴۰۴-۰۷-۰۱ ۲۳:۵۱' → Gregorian '2025-09-22 23:51:00'
    Returns both Gregorian string and JalaliDate for comparison
    """
    if not text:
        return "", None
    text = digits.fa_to_en(text.strip())
    try:
        date_part, time_part = text.split()
        y, m, d = map(int, date_part.split("-"))
        h, mm = map(int, time_part.split(":"))

        jd = JalaliDateTime(y, m, d, h, mm)
        g = jd.to_gregorian()
        return g.strftime("%Y-%m-%d %H:%M:%S"), JalaliDate(y, m, d)
    except:
        return text, None

def extract_body(soup):
    selectors = [
        "div.item-text[itemprop='articleBody'] p",
        "div.item-body div.item-text p",
        "div.item-body p",
        "article p"
    ]
    paragraphs = []
    for sel in selectors:
        ps = soup.select(sel)
        if ps:
            paragraphs.extend(p.get_text(strip=True) for p in ps if p.get_text(strip=True))
            if paragraphs:
                break
    return "\n".join(paragraphs).strip()

def extract_tags(soup):
    tags = [a.get_text(strip=True) for a in soup.select("section.box.tags ul li a")]
    return ", ".join(dict.fromkeys(tags))

def extract_title(soup, archive_title=""):
    t = soup.select_one("h1.title a[itemprop='headline']")
    if t and t.get_text(strip=True):
        return t.get_text(strip=True)
    t = soup.select_one("h1.title")
    if t and t.get_text(strip=True):
        return t.get_text(strip=True)
    return archive_title

csv_file = "khabaronline_archive_new.csv"
with open(csv_file, "a", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    f.seek(0, 2)
    if f.tell() == 0:
        writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    current = START_DATE
    while current <= END_DATE:
        dy, mn, yr = current.day, current.month, current.year
        print(f"\n📅 Crawling {yr}-{mn:02d}-{dy:02d}")

        stop_pagination = False

        for page in range(1, 101):
            if stop_pagination:
                break

            archive_url = f"{BASE}/archive?pi={page}&tp=1&ms=0&dy={dy}&mn={mn}&yr={yr}"
            print(f"   → Page {page}: {archive_url}")

            try:
                driver.get(archive_url)
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "section#box202, section.box.list ul li"))
                )
            except TimeoutException:
                print("      ⚠️ No archive items (timeout).")
                break

            soup = BeautifulSoup(driver.page_source, "html.parser")
            items = soup.select("section#box202 ul li.News")
            if not items:
                print("      ⚠️ No items found — stopping pagination.")
                break

            for li in items:
                a = li.select_one("h3 a[href*='/news/']")
                if not a:
                    continue

                link = urljoin(BASE, a.get("href"))
                if link in visited_links:
                    continue
                visited_links.add(link)

                archive_title = a.get_text(strip=True)
                summary_tag = li.select_one("p")
                summary = summary_tag.get_text(strip=True) if summary_tag else ""
                time_tag = li.select_one("time a, time")
                published, published_jalali = normalize_datetime(time_tag.get_text(strip=True)) if time_tag else ("", None)

                # 🛑 Stop pagination if article date ≠ current day
                if published_jalali and published_jalali < current:
                    print(f"      ⏹ Found article from {published_jalali} — stopping pagination for this day.")
                    stop_pagination = True
                    break

                try:
                    driver.get(link)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div.item-body, div.item-text"))
                    )
                    inner = BeautifulSoup(driver.page_source, "html.parser")

                    title = extract_title(inner, archive_title)
                    body = extract_body(inner)
                    tags = extract_tags(inner)

                    writer.writerow([title, published, summary, link, body, tags])
                    print(f"      ✅ Saved: {title[:80]}")
                    time.sleep(0.6)
                except Exception as e:
                    print(f"      ❌ Error fetching article {link}: {e}")
                    continue

        current += timedelta(days=1)

driver.quit()
print(f"\n✅ Finished. CSV saved to: {csv_file}")

# import csv
# import time
# from datetime import timedelta
# from urllib.parse import urljoin
# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import TimeoutException
# from bs4 import BeautifulSoup
# from persiantools.jdatetime import JalaliDate, JalaliDateTime
# from persiantools import digits
#
# BASE = "https://www.khabaronline.ir"
#
# # ✅ Crawl only from 1404-04-07 → 1404-04-11
# START_DATE = JalaliDate(1404, 4, 7)
# END_DATE = JalaliDate(1404, 4, 11)
#
# options = webdriver.ChromeOptions()
# options.add_argument("--headless")
# options.add_argument("--no-sandbox")
# options.add_argument("--disable-dev-shm-usage")
# driver = webdriver.Chrome(options=options)
#
# visited_links = set()
#
#
# def normalize_datetime(text):
#     """Convert Jalali datetime like '۱۴۰۴-۰۷-۰۱ ۲۳:۵۱' → Gregorian '2025-09-22 23:51:00'"""
#     if not text:
#         return ""
#     text = digits.fa_to_en(text.strip())
#     try:
#         date_part, time_part = text.split()
#         y, m, d = map(int, date_part.split("-"))
#         h, mm = map(int, time_part.split(":"))
#         jd = JalaliDateTime(y, m, d, h, mm)
#         g = jd.to_gregorian()
#         return g.strftime("%Y-%m-%d %H:%M:%S")
#     except Exception:
#         return text
#
#
# def extract_body(soup):
#     """Extract body paragraphs from article"""
#     selectors = [
#         "div.item-text[itemprop='articleBody'] p",
#         "div.item-body div.item-text p",
#         "div.item-body p",
#         "article p"
#     ]
#     paragraphs = []
#     for sel in selectors:
#         ps = soup.select(sel)
#         if ps:
#             paragraphs.extend(p.get_text(strip=True) for p in ps if p.get_text(strip=True))
#             if paragraphs:
#                 break
#     return "\n".join(paragraphs).strip()
#
#
# def extract_tags(soup):
#     tags = [a.get_text(strip=True) for a in soup.select("section.box.tags ul li a")]
#     return ", ".join(dict.fromkeys(tags))
#
#
# def extract_title(soup, archive_title=""):
#     """Extract article title"""
#     t = soup.select_one("h1.title a[itemprop='headline']")
#     if t and t.get_text(strip=True):
#         return t.get_text(strip=True)
#     t = soup.select_one("h1.title")
#     if t and t.get_text(strip=True):
#         return t.get_text(strip=True)
#     return archive_title
#
#
# csv_file = "khabaronline_archive_new.csv"
#
# # ✅ Open in append mode — do not overwrite existing data
# # ✅ Also only write the header if the file is new/empty
# try:
#     is_new_file = open(csv_file, "r", encoding="utf-8").read().strip() == ""
# except FileNotFoundError:
#     is_new_file = True
#
# with open(csv_file, "a", newline="", encoding="utf-8") as f:
#     writer = csv.writer(f)
#     if is_new_file:
#         writer.writerow(["title", "published", "summary", "link", "body", "tags"])
#
#     current = START_DATE
#     while current <= END_DATE:
#         dy, mn, yr = current.day, current.month, current.year
#         print(f"\n📅 Crawling {yr}-{mn:02d}-{dy:02d}")
#
#         for page in range(1, 101):
#             archive_url = f"{BASE}/archive?pi={page}&tp=1&ms=0&dy={dy}&mn={mn}&yr={yr}"
#             print(f"   → Page {page}: {archive_url}")
#
#             try:
#                 driver.get(archive_url)
#                 WebDriverWait(driver, 10).until(
#                     EC.presence_of_element_located((By.CSS_SELECTOR, "section#box202, section.box.list ul li"))
#                 )
#             except TimeoutException:
#                 print("   ⚠️ No archive items or timeout — moving to next day.")
#                 break  # go to next day if this page doesn't load
#             except Exception as e:
#                 print(f"   ⚠️ Error loading page: {e}")
#                 break
#
#             soup = BeautifulSoup(driver.page_source, "html.parser")
#             items = soup.select("section#box202 ul li.News")
#             if not items:
#                 print("   ⚠️ No items found on this page.")
#                 break
#
#             print(f"   Found {len(items)} items")
#
#             for li in items:
#                 a = li.select_one("h3 a[href*='/news/']")
#                 if not a:
#                     continue
#                 link = urljoin(BASE, a.get("href"))
#                 if link in visited_links:
#                     continue
#                 visited_links.add(link)
#
#                 archive_title = a.get_text(strip=True)
#                 summary_tag = li.select_one("p")
#                 summary = summary_tag.get_text(strip=True) if summary_tag else ""
#                 time_tag = li.select_one("time a, time")
#                 published = normalize_datetime(time_tag.get_text(strip=True)) if time_tag else ""
#
#                 try:
#                     driver.get(link)
#                     WebDriverWait(driver, 10).until(
#                         EC.presence_of_element_located((By.CSS_SELECTOR, "div.item-body, div.item-text"))
#                     )
#                     inner = BeautifulSoup(driver.page_source, "html.parser")
#
#                     title = extract_title(inner, archive_title)
#                     body = extract_body(inner)
#                     tags = extract_tags(inner)
#
#                     writer.writerow([title, published, summary, link, body, tags])
#                     print(f"      ✅ Saved: {title[:80]}")
#                     time.sleep(0.6)
#                 except Exception as e:
#                     print(f"      ❌ Error fetching article {link}: {e}")
#                     continue
#
#         current += timedelta(days=1)
#
# driver.quit()
# print(f"\n✅ Finished crawling. Data appended to: {csv_file}")

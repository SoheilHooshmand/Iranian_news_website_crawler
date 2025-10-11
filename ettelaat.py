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
from persiantools.jdatetime import JalaliDate
from persiantools import digits
from persiantools.jdatetime import JalaliDateTime


#tir -> 97 mordad->99
BASE = "https://www.ettelaat.com"

START_DATE = JalaliDate(1404, 4, 7)
END_DATE = JalaliDate(1404, 7, 7)

options = webdriver.ChromeOptions()
options.add_argument("--headless")   # uncomment for headless run
driver = webdriver.Chrome(options=options)

visited_links = set()


def normalize_archive_datetime(text):
    """
    Convert Persian datetime like '۱۴۰۴-۰۷-۰۷ ۰۸:۴۹' → Gregorian '2025-09-28 08:49:00'
    Returns empty string if invalid.
    """
    if not text or not isinstance(text, str):
        return ""

    # Convert Persian digits to English
    text = digits.fa_to_en(text.strip())

    try:
        # Split into date and time parts
        if " " in text:
            date_part, time_part = text.split()
        else:
            # Handle cases with no space (rare)
            date_part, time_part = text[:10], text[10:]

        y, m, d = map(int, date_part.split("-"))

        # Parse time (with or without seconds)
        parts = time_part.split(":")
        h = int(parts[0]) if len(parts) > 0 else 0
        mm = int(parts[1]) if len(parts) > 1 else 0
        ss = int(parts[2]) if len(parts) > 2 else 0

        # Convert Jalali → Gregorian
        g_date = JalaliDateTime(y, m, d, h, mm, ss).to_gregorian()

        # Format to standard AD datetime string
        return g_date.strftime("%Y-%m-%d %H:%M:%S")

    except Exception:
        return ""


def extract_article_body(soup):
    """Extract article body text"""
    selectors = [
        "div.item-text[itemprop='articleBody'] p",
        "div.item-text p",
        "div.item-body div.item-text p",
        "div.article-body p",
        "article p",
        "main p",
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
    """Extract tags from tag section"""
    tags = [a.get_text(strip=True) for a in soup.select("section.box.tags ul li a")]
    return ", ".join(dict.fromkeys(tags))

def extract_article_title(soup, archive_title=""):
    """Robust title extraction"""
    selectors = [
        "h1.first-title a[itemprop='headline']",
        "h1.first-title",
        "div.item-header h1.first-title a",
        "div.item-title h1.first-title a",
    ]
    for sel in selectors:
        t = soup.select_one(sel)
        if t and t.get_text(strip=True):
            return t.get_text(strip=True)
    meta = soup.select_one("meta[property='og:title'], meta[name='twitter:title']")
    if meta and meta.get("content"):
        return meta["content"].strip()
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    return archive_title

csv_file = "ettelaat_archive_new.csv"
with open(csv_file, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "published", "summary", "link", "body", "tags"])

    current = START_DATE
    while current <= END_DATE:
        dy, mn, yr = current.day, current.month, current.year
        for pi in range(1, 5):
            archive_url = f"{BASE}/archive?pi={pi}&ms=0&dy={dy}&mn={mn}&yr={yr}"
            print(f"\n=== Crawling date (Jalali) {yr}-{mn:02d}-{dy:02d}")
            print(f" --> archive page: {archive_url}")

            try:
                driver.get(archive_url)
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "section#box228, section.box.list, ul"))
                )
            except TimeoutException:
                print("    No archive items found (timeout).")
                current += timedelta(days=1)
                continue

            soup = BeautifulSoup(driver.page_source, "html.parser")
            items = soup.select("section#box228 ul li, section.box.list ul li, ul li")

            print(f"    Found {len(items)} items")

            for li in items:
                a = li.select_one("h3 a, figure a, .desc h3 a, a[href*='/news/']")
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
                published = normalize_archive_datetime(time_tag.get_text(strip=True)) if time_tag else ""

                try:
                    driver.get(link)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div.item-text, div.item-body, div.article-body, main"))
                    )
                    inner = BeautifulSoup(driver.page_source, "html.parser")

                    article_title = extract_article_title(inner, archive_title)
                    body = extract_article_body(inner)
                    tags = extract_tags(inner)

                    writer.writerow([article_title, published, summary, link, body, tags])
                    print(f"      Saved: {article_title[:80]}")
                    time.sleep(0.6)
                except Exception as e:
                    print(f"      Error fetching article {link}: {e}")
                    continue

        current += timedelta(days=1)

driver.quit()
print(f"\n✅ Finished. CSV saved to: {csv_file}")

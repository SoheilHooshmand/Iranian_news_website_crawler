import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime


def fetch_search_page(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.text
    else:
        raise Exception(f"Failed to fetch page: {response.status_code}")


def parse_news_items(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    news_items = []
    # Assuming news items are in a specific div or section, adjust selector as per actual HTML structure
    news_blocks = soup.select('.news-item')  # Placeholder selector, adjust based on actual class or tag
    for block in news_blocks:
        item = {
            'id': block.get('data-id', ''),  # Adjust attribute based on actual HTML
            'title': block.select_one('.title').get_text(strip=True) if block.select_one('.title') else '',
            'lead': block.select_one('.lead').get_text(strip=True) if block.select_one('.lead') else '',
            'publish_time': block.select_one('.news-time')['datetime'] if block.select_one('.news-time') else '',
            'url': block.select_one('a')['href'] if block.select_one('a') else ''
        }
        news_items.append(item)
    return news_items


def fetch_news_body(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        body = soup.select_one('#echo-detail').get_text(strip=True) if soup.select_one('#echo-detail') else ''
        return body
    else:
        raise Exception(f"Failed to fetch news body: {response.status_code}")


def save_to_json(data, filename):
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def main():
    base_url = "https://donya-e-eqtesad.com/newsstudios/search"
    try:
        # Fetch search page
        html_content = fetch_search_page(base_url)

        # Parse news items
        news_items = parse_news_items(html_content)

        # Fetch and add full body for each news item
        for item in news_items:
            if item['url']:
                item['body'] = fetch_news_body(f"https://donya-e-eqtesad.com{item['url']}")

        # Save to JSON
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_to_json({"news": news_items}, f"news_crawl_{timestamp}.json")
        print(f"Data saved to news_crawl_{timestamp}.json")

    except Exception as e:
        print(f"An error occurred: {e}")


if __name__ == "__main__":
    main()
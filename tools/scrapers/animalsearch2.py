import time
import json
import re
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import requests

# 1) Configuration
HEADLESS = True
SCROLL_PAUSE_SEC = 2
MAX_SCROLLS = 20   # stop after this many scrolls to avoid infinite
BASE_URL = "https://www.animalsearchuk.co.uk"
GALLERY_URLS = {
    'lost':   f"{BASE_URL}/case/searchlost?view=gallery&orderby=LostDate",
    'found':  f"{BASE_URL}/case/searchfound?view=gallery&orderby=LostDate",
}

# 2) Start headless Selenium
chrome_opts = Options()
if HEADLESS:
    chrome_opts.add_argument("--headless")
chrome_opts.add_argument("--disable-gpu")
driver = webdriver.Chrome(options=chrome_opts)

def scroll_and_get_source(url):
    driver.get(url)
    last_height = driver.execute_script("return document.body.scrollHeight")
    scrolls = 0
    while scrolls < MAX_SCROLLS:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE_SEC)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
        scrolls += 1
    return driver.page_source

def parse_gallery(html, status):
    """
    Parses the gallery HTML and returns a list of summaries for cats & dogs only.
    Each item: { status, type, name, summary_text, location, thumbnail_url, detail_url }
    """
    soup = BeautifulSoup(html, "html.parser")
    items = []
    # Each card is an H4 + its following siblings
    for h4 in soup.find_all("h4"):
        text = h4.get_text(strip=True)
        m = re.match(r'(Missing|Found)\s+(cat|dog)\s*"([^"]+)"', text, re.IGNORECASE)
        if not m:
            continue
        rec_status, animal_type, name = m.groups()
        # summary (e.g. "Has been missing for 2 days")
        summary = h4.find_next_sibling(text=re.compile(r'Has been'))
        # location (in the next <p> or text node after "Missing from:")
        loc_tag = h4.find_next(string=re.compile(r'Missing from:|Found in:'))
        location = loc_tag.find_next().strip() if loc_tag else ""
        # image & detail link
        parent = h4.parent
        img_tag = parent.find("img")
        thumbnail_url = img_tag['src'] if img_tag else ""
        link_tag = parent.find("a", href=True)
        detail_url = BASE_URL + link_tag['href'] if link_tag else ""
        items.append({
            "status": rec_status.lower(),
            "animal":  animal_type.lower(),
            "name":     name,
            "summary":  summary.strip() if summary else "",
            "location": location,
            "thumbnail": thumbnail_url,
            "detail_url": detail_url
        })
    return items

def parse_detail_page(url):
    """
    Fetches a detail page via requests and parses out:
    - full description
    - exact lost/found date
    - any extra fields in the sidebar
    - all image URLs (full size)
    """
    resp = requests.get(url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    data = {}
    # Example: description is in a div with class 'case-description'
    desc = soup.select_one(".case-description")
    data['description'] = desc.get_text(strip=True) if desc else ""
    # Date field: find dt/dd pairs
    for dt, dd in zip(soup.select("dt"), soup.select("dd")):
        key = dt.get_text(strip=True).rstrip(':').lower().replace(' ', '_')
        data[key] = dd.get_text(strip=True)
    # Images: look for all <a class="fancybox" href="...">
    imgs = [a['href'] for a in soup.select("a.fancybox[href]")]
    data['images'] = imgs
    return data

def scrape_all():
    results = []
    for status, url in GALLERY_URLS.items():
        gallery_html = scroll_and_get_source(url)
        summary_items = parse_gallery(gallery_html, status)
        for item in summary_items:
            detail = parse_detail_page(item['detail_url'])
            record = {**item, **detail}
            results.append(record)
    return results

if __name__ == "__main__":
    all_pets = scrape_all()
    # save to JSON
    with open("pets_lost_found.json", "w", encoding="utf-8") as f:
        json.dump(all_pets, f, ensure_ascii=False, indent=2)
    print(f"Scraped {len(all_pets)} records.")


"""Thu thập danh sách tin bán đất tại TP.HCM trên Batdongsan.vn."""

import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from src.scrapers.common.client import same_origin
from src.scrapers.common.pipeline import run_listing
from src.scrapers.common.utils import clean_text, get_output_csv_path, get_project_root

SITE = "batdongsan"
ORIGIN = "https://batdongsan.vn"
START_URL = ORIGIN + "/ban-dat-ho-chi-minh"
LISTING_PATH = re.compile(r"/ban-dat-ho-chi-minh(?:/p([1-9]\d*))?")
DETAIL_PATH = re.compile(r"/[^/]+-r\d+")
ROOT = get_project_root(__file__)
LISTING_CSV = get_output_csv_path(ROOT, SITE, "listing_batdongsan_vn.csv")


def url_match(url, pattern):
    if not same_origin(url, ORIGIN):
        return None
    return pattern.fullmatch(urlsplit(url).path.rstrip("/"))


def extract_listings(soup: BeautifulSoup, page_url: str):
    seen = set()
    for anchor in soup.select("a.card-cm[href]"):
        url = urljoin(page_url, anchor["href"])
        match = url_match(url, DETAIL_PATH)
        title = clean_text(anchor.get("title"))
        if match and title and match[0] not in seen:
            seen.add(match[0])
            yield title, ORIGIN + match[0]


def next_page_url(soup: BeautifulSoup, page_url: str):
    current = int(url_match(page_url, LISTING_PATH)[1] or 1)
    for anchor in soup.select("a[href]"):
        match = url_match(urljoin(page_url, anchor["href"]), LISTING_PATH)
        if match and match[1] and int(match[1]) == current + 1:
            return ORIGIN + match[0]
    return None


def main(target_count: int, *, restart_listing=False):
    return run_listing(
        START_URL, LISTING_CSV, extract_listings, next_page_url, target_count,
        site=SITE, restart=restart_listing,
    )

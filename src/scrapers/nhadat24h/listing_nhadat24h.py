"""Thu thập tiêu đề và URL tin bán từ danh mục TP.HCM."""

import re
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from src.scrapers.common.client import same_origin
from src.scrapers.common.pipeline import run_listing
from src.scrapers.common.utils import get_output_csv_path, get_project_root

START_URL = "https://nhadat24h.net/nha-dat-ban-thanh-pho-ho-chi-minh"
LISTING_PATH = urlsplit(START_URL).path
PROJECT_ROOT = get_project_root(__file__, levels_up=3)
CSV_PATH = get_output_csv_path(PROJECT_ROOT, "nhadat24h", "listing_nhadat24h.csv")


def extract_listings(soup: BeautifulSoup, page_url: str):
    results = []
    for title_element in soup.select("a[href] .a-title-0"):
        title = title_element.get_text(" ", strip=True)
        anchor = title_element.find_parent("a", href=True)
        link = urljoin(page_url, anchor["href"])
        parts = urlsplit(link)
        path = parts.path.rstrip("/")
        if not title or not same_origin(link, START_URL):
            continue
        if not path.startswith("/ban-") or not re.search(r"-ID[0-9]+$", path, re.I):
            continue
        canonical_url = urlunsplit((parts.scheme, parts.netloc, path, "", ""))
        results.append((title, canonical_url))
    return results


def next_page_url(soup: BeautifulSoup, page_url: str):
    for anchor in soup.select("#divButtonPaging a[href]"):
        if anchor.get_text(strip=True) != "»":
            continue
        link = urljoin(page_url, anchor["href"])
        path = urlsplit(link).path.rstrip("/")
        if same_origin(link, START_URL) and re.fullmatch(
            rf"{re.escape(LISTING_PATH)}/page[0-9]+", path
        ):
            return link
        raise ValueError("Link trang sau nằm ngoài danh mục bán tại TP.HCM.")
    return None


def main(target_count: int, *, restart_listing=False):
    return run_listing(
        START_URL, CSV_PATH, extract_listings, next_page_url, target_count,
        site="nhadat24h", restart=restart_listing,
    )


if __name__ == "__main__":
    from main import main as run_cli

    raise SystemExit(run_cli(default_site="nhadat24h", default_stage="listing"))

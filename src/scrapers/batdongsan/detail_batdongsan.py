"""Đọc chi tiết tin bán đất tại TP.HCM theo định dạng CSV dùng chung."""

import re

from bs4 import BeautifulSoup

from src.scrapers.common.pipeline import fetch_detail, run_details
from src.scrapers.common.utils import get_output_csv_path, get_text

from .listing_batdongsan import DETAIL_PATH, LISTING_CSV, ROOT, SITE, url_match

DETAIL_CSV = get_output_csv_path(ROOT, SITE, "detail_batdongsan_vn.csv")
FAILED_CSV = get_output_csv_path(ROOT, SITE, "failed_urls_vn.csv")


def extract_specs(soup):
    # Các nhãn dưới đây thuộc khối chi tiết, tránh lấy số từ bộ lọc tìm kiếm.
    specs = {}
    for label in soup.select(".slide-description .footer .label, .box-characteristics .line-label, .mat-42 .label"):
        value = label.find_next_sibling(class_=["value", "line-text"])
        if value:
            specs.setdefault(label.get_text(" ", strip=True).rstrip(":").casefold(),
                             value.get_text(" ", strip=True))
    return specs


def parse_detail(soup: BeautifulSoup, url: str):
    title = get_text(soup, ".slide-description h1")
    if not title:
        return {"title": None}
    breadcrumb = [a.get_text(" ", strip=True) for a in soup.select(".slide-description .re__breadcrumb a")]
    labels = [part.casefold() for part in breadcrumb]
    if "bán đất" not in labels or "hồ chí minh" not in labels:
        raise ValueError("Danh mục tin không xác nhận bán đất tại TP.HCM.")
    specs = extract_specs(soup)
    location = ", ".join(breadcrumb[labels.index("bán đất") + 1:])
    price = specs.get("mức giá")
    if price and re.search(r"/\s*m[²2]", price, re.I):
        price = None
    return {
        "title": title,
        "price": price,
        "area": specs.get("diện tích"),
        "location": location,
        "property_type": "Đất",
        "bedrooms": specs.get("số phòng ngủ"),
        "bathrooms": specs.get("số phòng tắm, vệ sinh"),
        "direction": specs.get("hướng đất") or specs.get("hướng nhà"),
        "floors": specs.get("số tầng"),
        "legal_status": specs.get("pháp lý"),
        "description": get_text(soup, ".row.mt-2 > .text"),
        "url": url,
        "published_at_raw": specs.get("ngày đăng"),
        "updated_at_raw": specs.get("ngày cập nhật"),
    }


def scrape_detail(session, url):
    if not url_match(url, DETAIL_PATH):
        return None, "invalid_url"
    return fetch_detail(session, url, parse_detail)


def main(target_count: int, *, retry_errors=False):
    return run_details(
        LISTING_CSV, DETAIL_CSV, FAILED_CSV, scrape_detail, target_count,
        site=SITE, retry_errors=retry_errors,
    )

"""Đọc tin bán tại TP.HCM theo cấu trúc CSV raw dùng chung."""

import re

from bs4 import BeautifulSoup, NavigableString

from src.scrapers.common.client import same_origin
from src.scrapers.common.pipeline import fetch_detail, run_details
from src.scrapers.common.utils import clean_text, get_output_csv_path, get_project_root, get_text

from .listing_nhadat24h import START_URL

PROJECT_ROOT = get_project_root(__file__, levels_up=3)
INPUT_FILE = get_output_csv_path(PROJECT_ROOT, "nhadat24h", "listing_nhadat24h.csv")
OUTPUT_FILE = get_output_csv_path(PROJECT_ROOT, "nhadat24h", "detail_nhadat24h.csv")
FAILED_FILE = get_output_csv_path(PROJECT_ROOT, "nhadat24h", "failed_urls.csv")


def get_price_and_area(block):
    """Giữ đơn vị giá và diện tích như trang chi tiết hiển thị."""
    area_element = block.select_one("label.strong2")
    price_parts = []
    for node in block.descendants:
        if area_element is not None and node is area_element:
            break
        if isinstance(node, NavigableString):
            price_parts.append(str(node))

    price_line = clean_text(" ".join(price_parts)) or ""
    price = re.sub(r"^Cần bán\s*:\s*", "", price_line, flags=re.I)
    price = price.strip(" -–:") or None
    if area_element is None:
        return price, None

    area = clean_text(area_element.get_text(" ", strip=True))
    unit_match = re.match(r"\s*(m²|m2)\b", "".join(
        str(node) for node in area_element.next_siblings if isinstance(node, NavigableString)
    ), flags=re.I)
    if area and unit_match:
        area = f"{area} {unit_match.group(1)}"
    return price, area


def get_property_info(detail):
    info = {}
    for row in detail.select(".dv-tb-tsbds tr"):
        label = row.select_one("td.col1")
        value = label.find_next_sibling("td") if label else None
        if label is not None and value is not None:
            name = label.get_text(" ", strip=True).casefold()
            info[name] = clean_text(value.get_text(" ", strip=True)) or None
    return info


def get_legal_status(detail):
    for paragraph in detail.select("p"):
        text = paragraph.get_text(" ", strip=True)
        if text.casefold().startswith("tình trạng pháp lý:"):
            return clean_text(text.partition(":")[2]) or None
    return None


def get_dates(detail):
    # Chỉ gán ngày khi nhãn trên trang xác định rõ đăng mới hay cập nhật.
    text = get_text(detail, 'label[id$="_lbDate"]') or ""
    for label in ("Ngày đăng", "Cập nhật"):
        match = re.fullmatch(rf"{label}(?:\s*:\s*|\s+)(.+)", text, flags=re.I)
        if match:
            return (match[1], None) if label == "Ngày đăng" else (None, match[1])
    return None, None


def parse_detail(soup: BeautifulSoup, url: str):
    detail = soup.select_one(".dv-ct-detail")
    if detail is None:
        return {"title": None}

    location = get_text(detail, 'label[id$="_lbTinhThanh"]')
    if not location:
        raise ValueError("Thiếu địa chỉ chi tiết để xác nhận phạm vi TP.HCM.")
    city = location.rsplit(",", maxsplit=1)[-1].strip().casefold()
    if not re.fullmatch(r"(?:(?:tp\.?|thành phố)\s*)?(?:hồ chí minh|hcm|tphcm)", city):
        raise ValueError("Địa chỉ chi tiết không xác nhận thuộc TP.HCM.")

    price_block = detail.select_one('label[id$="_lbGiaDienTich"]')
    if price_block is None:
        raise ValueError("Thiếu khối giá và diện tích của tin bán.")
    if not re.match(r"^Cần bán\s*:", price_block.get_text(" ", strip=True), flags=re.I):
        raise ValueError("Khối giá không xác nhận đây là tin bán.")
    price, area = get_price_and_area(price_block)
    info = get_property_info(detail)
    published_at, updated_at = get_dates(detail)

    return {
        "title": get_text(detail, "h1"),
        "price": price,
        "area": area,
        "location": location,
        "property_type": get_text(detail, 'label[id$="_lbLoaiBDS"]'),
        "bedrooms": info.get("phòng ngủ"),
        "bathrooms": info.get("phòng wc"),
        "direction": info.get("hướng"),
        "floors": info.get("số tầng"),
        "legal_status": get_legal_status(detail),
        "description": get_text(detail, ".dv-txt-mt"),
        "url": url,
        "published_at_raw": published_at,
        "updated_at_raw": updated_at,
    }


def scrape_detail(session, url):
    if not same_origin(url, START_URL):
        return None, "invalid_url"
    return fetch_detail(session, url, parse_detail)


def main(target_count: int, *, retry_errors=False):
    return run_details(
        INPUT_FILE, OUTPUT_FILE, FAILED_FILE, scrape_detail, target_count,
        site="nhadat24h", retry_errors=retry_errors,
    )


if __name__ == "__main__":
    from main import main as run_cli

    raise SystemExit(run_cli(default_site="nhadat24h", default_stage="detail"))

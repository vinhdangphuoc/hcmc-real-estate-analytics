"""Kiểm tra độ nhất quán của nhãn giá và diện tích trước khi tạo tập ứng viên.

Mỗi quy tắc chỉ gắn cờ khi có bằng chứng cụ thể trong chính tin đăng (tiêu đề,
mô tả) hoặc khi đơn giá nằm ngoài khoảng có thể xảy ra cho loại tài sản. Tin bị
gắn cờ được cách ly khỏi tập ứng viên; dữ liệu nguồn và dữ liệu sạch giữ nguyên.
"""

import re

import numpy as np
import pandas as pd

from src.preprocessing.analysis_data import text_district
from src.preprocessing.cleaning import normalize_text

# Tin quảng cáo đồ bảo hộ lao động đăng nhầm chuyên mục nhà đất (gặp ở Nhà Đất 24h).
NON_PROPERTY_PRODUCT = re.compile(
    r'\b(?:gang tay|giay bao ho|giay safety|ung bao ho|ung cao su|ung jogger|jogger|ansell'
    r'|bao ho lao dong|kinh bao ho|mu bao ho|quan ao bao ho|khau trang|day dai an toan)\b'
)

# Giá tổng có chỉ dấu rõ ngay trước số tiền. Bỏ các tiêu đề có nhiều cách đọc số.
_SPLIT_NUMBER = re.compile(r'\d\s*[.,]?\s+\d+\s*(?:ty|trieu)\b|\d\s*ty\s*\d')
_NOT_TOTAL = re.compile(
    r'(?:ty|trieu)\s*/|/\s*m2|\b(?:dat coc|coc|tra truoc|thanh toan|gia tu|chi tu|tu \d|von|gop'
    r'|giam|ha gia|ha chao|chiet khau|ck|booking|cho thue|thu nhap|dong tien)\b|/\s*(?:thang|nam)'
)
_AMOUNT = re.compile(r'(?<![\d.,])(\d+(?:[.,]\d+)?)\s*(ty|trieu)\b')
_AREA = re.compile(r'(?<![\d.,x*])(\d{1,4}(?:[.,]\d{1,2})?)\s*m(?:2|²|\^2)(?!\w)')
# Viết tắt 'DT: 95,6' hoặc 'DT 95,6' không kèm đơn vị. Bỏ kích thước 'DT 4x16', mã đường
# 'DT741' (số dính chữ) và doanh thu 'dt 360tr/năm'.
_AREA_DT = re.compile(
    r'\bdt(?:\s*[:.]\s*|\s+)(\d{1,4}(?:[.,]\d{1,2})?)'
    r'(?![\d.,]|\s*(?:[x×*/%]|tr\b|trieu|ty|ti\b|t\b|k\b))'
)
_TEXT_TOTAL = re.compile(r'(?<![\d.,])(\d{1,3}(?:[.,]\d{1,3})?)\s*(?:ty|ti)\b')

# Khoảng đơn giá có thể xảy ra (triệu đồng/m²). Ngoài khoảng này nhãn gần như chắc sai đơn vị.
APARTMENT_UNIT_RANGE = (10, 1_000)
URBAN_HOUSE_MIN_UNIT = 15
URBAN_DISTRICT = re.compile(r'^(?:Quận\s|Thành phố Thủ Đức$)')


def anchored_title_price(title):
    """Một giá tổng đứng ngay sau 'giá', 'chỉ' hoặc 'chốt'; trả NaN khi mơ hồ."""
    if not title or _SPLIT_NUMBER.search(title) or _NOT_TOTAL.search(title):
        return np.nan
    amounts = _AMOUNT.findall(title)
    if len(amounts) != 1:
        return np.nan
    amount, unit = amounts[0]
    if re.fullmatch(r'[1-9]\d*[.,]\d{3}', amount):
        return np.nan
    anchor = rf'\b(?:gia(?:\s+ban)?|chi(?:\s+con)?|chot)\s*[:=]?\s*{re.escape(amount)}\s*{unit}\b'
    if not re.search(anchor, title):
        return np.nan
    return float(amount.replace(',', '.')) * (1e9 if unit == 'ty' else 1e6)


def single_title_area(title):
    """Diện tích duy nhất có đơn vị m² trong tiêu đề."""
    title = title or ''
    values = {float(value.replace(',', '.')) for value in _AREA.findall(title) + _AREA_DT.findall(title)}
    return values.pop() if len(values) == 1 else np.nan


def _near_power_of_ten(ratio, powers=(10, 100), tolerance=.04):
    near = pd.Series(False, index=ratio.index)
    for power in powers:
        near |= ratio.between(power * (1 - tolerance), power * (1 + tolerance))
        near |= ratio.between(1 / (power * (1 + tolerance)), 1 / (power * (1 - tolerance)))
    return near.fillna(False)


def _unit_matches_text_total(unit_million, area, amounts):
    """Đơn giá (triệu/m²) trùng một giá tổng 'X tỷ' trong văn bản: giá đã bị nhập vào ô đơn giá."""
    if not np.isfinite(unit_million) or not np.isfinite(area) or unit_million >= 30:
        return False
    # Với diện tích khoảng 1.000 m², đơn giá triệu/m² trùng giá tỷ theo định nghĩa.
    if 900 <= area <= 1_100 or not 20 <= unit_million * 1_000 / area <= 2_000:
        return False
    return any(value >= 1 and abs(unit_million - value) <= .015 * value for value in amounts)


def label_consistency_flags(frame, normalized_titles=None):
    """Trả cờ theo tin và bằng chứng giá/diện tích đọc được từ tiêu đề."""
    titles = (frame.title.fillna('').map(normalize_text)
              if normalized_titles is None else normalized_titles)
    descriptions = frame.description.fillna('').map(normalize_text)
    price = pd.to_numeric(frame.price_vnd, errors='coerce')
    area = pd.to_numeric(frame.area_m2, errors='coerce')
    unit_million = price.div(area.where(area.gt(0))).div(1e6)

    title_price = titles.map(anchored_title_price)
    title_area = titles.map(single_title_area)
    text_totals = (titles + '\n' + descriptions).map(
        lambda text: [float(value.replace(',', '.')) for value in _TEXT_TOTAL.findall(text)]
    )
    family = frame.property_family
    district = frame.district.astype('string')
    # Khi nguồn không ghi quận, chỉ dùng quận đọc được rõ từ tiêu đề/mô tả (cùng quy tắc với district_enriched).
    low_house = family.eq('Nhà thấp tầng') & unit_million.lt(URBAN_HOUSE_MIN_UNIT) & district.isna()
    district = district.copy()
    district.loc[low_house] = [
        text_district(title, description)
        for title, description in frame.loc[low_house, ['title', 'description']].itertuples(index=False, name=None)
    ]
    urban_house = family.eq('Nhà thấp tầng') & district.fillna('').str.match(URBAN_DISTRICT)
    low, high = APARTMENT_UNIT_RANGE
    flags = pd.DataFrame({
        'non_property_product': titles.str.contains(NON_PROPERTY_PRODUCT),
        'price_title_decimal_shift': _near_power_of_ten(price / title_price),
        'area_title_decimal_shift': _near_power_of_ten(area / title_area.where(title_area.ge(10))),
        'unit_price_matches_text_total': pd.Series([
            _unit_matches_text_total(u, a, values)
            for u, a, values in zip(unit_million, area, text_totals)
        ], index=frame.index),
        'unit_price_implausible_family': (
            (family.eq('Căn hộ') & ~unit_million.between(low, high) & unit_million.notna())
            | (urban_house & unit_million.lt(URBAN_HOUSE_MIN_UNIT))
        ).fillna(False),
    }, index=frame.index)
    evidence = pd.DataFrame({
        'title_anchored_price_vnd': title_price.where(flags.price_title_decimal_shift),
        'title_area_m2': title_area.where(flags.area_title_decimal_shift),
    }, index=frame.index)
    return flags.astype(bool), evidence

"""Quy tắc và đầu ra cho bước làm sạch tin đăng bất động sản."""
import re

import numpy as np
import pandas as pd

from src.preprocessing.cleaning import (
    RULES, extract_monthly_rent, listing_text_features, listing_url_key,
    normalize_text, parse_location, split_dual_address, ward_key,
)
from src.preprocessing.standardize import comparison_keys
from src.preprocessing.text_duplicates import near_text_pairs


SEED = 42
MIN_IQR_N = 50  # Tránh ước lượng tứ phân vị từ nhóm quá ít quan sát.
MIN_AREA_N = 30  # Chỉ so sánh khu vực có tối thiểu 30 tin trong mẫu.
CORE_FAMILIES = ['Nhà thấp tầng', 'Đất ở', 'Căn hộ']
ROOM_FAMILIES = ['Nhà thấp tầng', 'Căn hộ', 'Biệt thự']
MISSING_INDICATORS = ['bedrooms_missing', 'bathrooms_missing']
EDA_COLUMNS = ['property_family', 'log_area_m2', *MISSING_INDICATORS]
NUMERIC_COLS = ['price_vnd', 'area_m2', 'price_per_m2_vnd',
                'bedrooms', 'bathrooms', 'floors', 'listing_age_days']
TIME_COLS = ['published_at', 'updated_at', 'scraped_at_datetime']
FAMILY_MAP = {
    'Nhà phố / Nhà liền kề': 'Nhà thấp tầng',
    'Nhà mặt tiền': 'Nhà thấp tầng',
    'Nhà riêng / Nhà nguyên căn': 'Nhà thấp tầng',
    'Đất nền / Đất thổ cư': 'Đất ở',
    'Căn hộ chung cư': 'Căn hộ',
    'Biệt thự': 'Biệt thự',
    'Kho, nhà xưởng': 'Công nghiệp / thương mại',
    'Nhà hàng / Khách sạn / Officetel / Mini': 'Công nghiệp / thương mại',
    'Đất nông nghiệp / Lâm nghiệp': 'Đất nông nghiệp',
}
REQUIRED = {
    'id', 'source', 'url', 'title', 'description', 'price_text', 'area_text',
    'price_is_negotiable', 'location_raw', 'property_type_group',
    'district', 'province_new', 'ward_new', 'in_hcm_scope',
    'direction', 'legal_status_group', 'listing_status', 'data_issues',
    'is_duplicate', 'is_cross_source_candidate', 'updated_at_is_estimated',
    *NUMERIC_COLS, *TIME_COLS,
}

def missing_information(series):
    """Thiếu thông tin gồm NA, chuỗi rỗng và nhãn không xác định."""
    text = series.astype('string').str.strip().str.casefold()
    return (series.isna() | text.isin([
        '', 'không xác định', 'khác / không xác định',
    ])).fillna(True)


def load_processed(path):
    """Đọc kết quả của bước chuẩn hóa, khôi phục kiểu số, boolean và thời gian UTC."""
    frame = (pd.read_parquet(path) if path.suffix == '.parquet'
             else pd.read_csv(path, low_memory=False))
    missing = REQUIRED - set(frame.columns)
    if missing:
        raise ValueError(f'Dữ liệu đã chuẩn hóa thiếu cột: {sorted(missing)}')
    if frame.empty or frame.id.isna().any() or frame.id.duplicated().any():
        raise ValueError('Dữ liệu phải có dòng và id duy nhất, không thiếu.')
    for column in NUMERIC_COLS:
        frame[column] = pd.to_numeric(frame[column], errors='coerce').astype('float64')
    for column in TIME_COLS:
        frame[column] = pd.to_datetime(
            frame[column], errors='coerce', utc=True, format='mixed',
        )
    for column in ['in_hcm_scope', 'is_duplicate', 'price_is_negotiable',
                   'is_cross_source_candidate', 'updated_at_is_estimated']:
        values = frame[column].astype('string').str.strip().str.casefold()
        parsed = values.map({'true': True, 'false': False, '1': True,
                             '0': False, '1.0': True, '0.0': False})
        if (frame[column].notna() & parsed.isna()).any():
            raise ValueError(f'Cột {column} có boolean chưa chuẩn.')
        frame[column] = parsed.astype('boolean')
    # Parquet gộp nhiều nguồn có thể đọc cột văn bản dưới dạng object.
    for column in frame.select_dtypes(include='object'):
        frame[column] = frame[column].astype('string')
    return frame



def apply_numeric_limits(frame):
    """Tạo bản phân tích và mặt nạ các ô vượt ngưỡng.

    Bản phân tích đặt đơn giá thành thiếu khi thiếu giá hoặc diện tích, đồng
    thời bổ sung nhóm loại hình dùng trong EDA.
    """
    result = frame.copy()
    bounds = {
        'price_vnd': (RULES['PRICE_MIN'], RULES['PRICE_MAX']),
        'area_m2': (RULES['AREA_MIN'], RULES['AREA_MAX']),
        'price_per_m2_vnd': (RULES['PPM2_MIN'], RULES['PPM2_MAX']),
        'bedrooms': (0, RULES['ROOM_MAX']),
        'bathrooms': (0, RULES['ROOM_MAX']),
        'floors': (RULES['FLOOR_MIN'], RULES['FLOOR_MAX']),
    }
    invalid = pd.DataFrame(False, index=frame.index, columns=bounds)
    for column, (lower, upper) in bounds.items():
        invalid[column] = result[column].notna() & ~result[column].between(lower, upper)
        result.loc[invalid[column], column] = np.nan
    no_denominator = result.price_vnd.isna() | result.area_m2.isna()
    result.loc[no_denominator, 'price_per_m2_vnd'] = np.nan
    result['property_family'] = result.property_type_group.map(
        FAMILY_MAP,
    ).fillna('Chưa phân loại chắc chắn')
    return result, invalid


def classify_transactions(frame):
    """Nhận diện tín hiệu giao dịch; không phải nhãn đã xác minh."""
    title = frame.title.fillna('').map(normalize_text)
    original = frame.title.fillna('').str.casefold()
    slug = frame.url.fillna('').str.replace(r'^https?://[^/]+/', '', regex=True).str.lower()
    # Giữ dấu ở từ “bán” để không nhầm với “bàn giao”.
    sale = original.str.contains(r'\b(?:bán|chuyển\s+nhượng|sang\s+nhượng|mở\s+bán)\b')
    sale |= slug.str.contains(r'^(?:post/)?(?:ban-|chuyen-nhuong-|can-ban-|sang-nhuong-)')
    rent = title.str.contains(r'^\W*(?:(?:chinh chu|gap|can)\s+)?cho\s+thue\b')
    rent |= slug.str.contains(r'^(?:post/)?(?:cho-thue-|can-thue-)')
    mixed = title.str.contains(
        r'\b(?:ban|chuyen nhuong|sang nhuong)\s*(?:-|/|hoac|va)\s*(?:cho\s+)?thue\b'
        r'|\bcho\s+thue\s*(?:-|/|hoac|va)\s*(?:ban|chuyen nhuong)\b'
    )
    return pd.Series(np.select(
        [mixed | (rent & sale), rent, sale],
        ['mixed_or_conflict', 'rent_evidence', 'sale_evidence'],
        default='unverified',
    ), index=frame.index, dtype='string')


def price_risk_flags(frame):
    """Chỉ gắn cờ ngữ cảnh khoản thanh toán và giá chào chưa xác định."""
    title = frame.title.fillna('').map(normalize_text)
    price = frame.price_text.fillna('').map(normalize_text)
    partial = title.str.contains(
        r'\b(?:chi can|dat coc|tra truoc|thanh toan|dong truoc|booking|tien coc)\b'
        r'|\btt\s*[:=]?\s*\d+(?:[.,]\d+)?\s*(?:ty|trieu)\s*(?:nhan nha|nhan can)\b'
    ) | price.str.contains(r'/\s*(?:thang|nam)|moi thang')
    offer = title.str.contains(
        r'\b(?:gia tu|tra gop|suat noi bo|gio hang|ro hang|gia du kien)\b'
    )
    return partial, offer


def property_conflicts(frame):
    """So nhãn nguồn với tín hiệu rõ ở đầu tiêu đề, không đổi nhãn."""
    title = frame.title.fillna('').map(normalize_text).str.replace(r'^\W+', '', regex=True)
    apartment = title.str.contains(
        r'^(?:(?:can|chinh chu)\s+)?ban\s+can\s+ho\b'
        r'|^can\s+ho\s+(?:chung\s+cu|cao\s+cap|\d+\s*pn)\b'
    )
    land = title.str.contains(r'^(?:ban\s+)?dat\s+(?:nen|tho cu|nong nghiep|trong cay)\b')
    house = title.str.contains(r'^(?:ban\s+)?nha\s+(?:rieng|pho|nguyen can)\b')
    family = frame.property_family
    return (apartment & family.ne('Căn hộ')) | (house & family.ne('Nhà thấp tầng')) | (
        land & ~family.isin(['Đất ở', 'Đất nông nghiệp', 'Chưa phân loại chắc chắn'])
    )


def combine_flags(flags):
    """Gộp mặt nạ thành một cột để giữ bảng audit gọn."""
    result = pd.Series('', index=flags.index, dtype='string')
    for column in flags:
        result.loc[flags[column].fillna(False)] += column + ';'
    return result.str.rstrip(';')

# Mỗi ngoại lệ yêu cầu nguồn, URL và nội dung cùng khớp.
LISTING_REVIEW_RULES = (
    (
        'Guland',
        'https://guland.vn/post/bui-dinh-tuy-ke-phan-dang-luu-60m2-2-tang-hem-xe-hoi-san-rong-10m-71-ty-2714503',
        'correct_floors', '60', '2',
        r'\b2\s+tang\b', r'tret\s*\+\s*1\s+lau',
        'Tiêu đề ghi 2 tầng và mô tả ghi trệt + 1 lầu',
    ),
    (
        'CafeLand',
        'https://nhadat.cafeland.vn/eaton-park-quan-2-ban-can-goc-2pn-view-landmark-81-2555982.html',
        'flag_property_conflict', 'Nhà thấp tầng', 'Căn hộ',
        r'\beaton park\b', r'can ho 2 phong ngu',
        'Tiêu đề Eaton Park và mô tả căn hộ 2 phòng ngủ mâu thuẫn với nhãn nhà',
    ),
)

def apply_listing_reviews(frame):
    """Áp dụng đối chiếu theo nguồn, URL và nội dung còn khớp."""
    result = frame.copy()
    conflict = pd.Series(False, index=frame.index)
    records = []
    title = result.title.fillna('').map(normalize_text)
    description = result.description.fillna('').map(normalize_text)
    keys = result.url.map(listing_url_key)
    for source, url, action, before, after, title_pattern, description_pattern, evidence in LISTING_REVIEW_RULES:
        key = listing_url_key(url)
        matched = (
            result.source.eq(source) & keys.map(lambda value: key is not None and value == key)
            & title.str.contains(title_pattern) & description.str.contains(description_pattern)
        )
        if action == 'correct_floors':
            matched &= result.floors.eq(float(before))
            result.loc[matched, 'floors'] = float(after)
        elif action == 'flag_property_conflict':
            matched &= result.property_family.eq(before)
            conflict |= matched
        else:
            raise ValueError(f'Thao tác đối chiếu chưa hỗ trợ: {action}')
        for row in result.loc[matched, ['id', 'source', 'url']].itertuples(index=False):
            records.append([row.id, row.source, row.url, action, before, after, evidence])
    return result, conflict, pd.DataFrame(records, columns=[
        'id', 'source', 'url', 'action', 'expected_value', 'replacement_value', 'evidence',
    ])



def title_total_price(title):
    """Một số tiền có chỉ dấu giá bán rõ. Bỏ trường hợp nhiều mức hoặc theo đơn vị khác."""
    if re.search(r'(?:ty|trieu)\s*/|\b(?:dat coc|tra truoc|thanh toan|gia tu|gia moi)\b', title):
        return np.nan
    amounts = re.findall(r'(?<![\d.,])(\d+(?:[.,]\d+)?)\s*(ty|trieu)\b', title)
    if len(amounts) != 1 or not re.search(r'\b(?:gia|chi voi|chi)\s*[:=]?\s*\d', title):
        return np.nan
    amount, unit = amounts[0]
    if re.fullmatch(r'[1-9]\d*[.,]\d{3}', amount):
        return np.nan
    return float(amount.replace(',', '.')) * (1e9 if unit == 'ty' else 1e6)


def text_district(title, description):
    """Chấp nhận quận trong cụm địa chỉ tài sản rõ và bỏ qua dấu hiệu địa điểm lân cận."""
    from src.preprocessing.cleaning import extract_description_features, normalize_district

    contextual = extract_description_features(description, fields=['district']).get('district')
    named = r'(?:1[0-2]|[1-9]|binh tan|binh thanh|go vap|phu nhuan|tan binh|tan phu|thu duc|cu chi|hoc mon|binh chanh|nha be|can gio)'
    accepted = set()
    # Chỉ lấy quận số trong tiêu đề khi toàn bộ tiêu đề có một quận và rõ ngữ cảnh.
    title = normalize_text(title)
    nearby = r'\b(?:gan|cach|sat|doi dien|lien ke|ket noi|giap|huong ve|di chuyen|benh vien|truong|qua|sang)\b'
    numbered = re.findall(r'\b(?:quan\s+|q\.?\s*)(1[0-2]|[1-9])\b', title)
    ambiguous = re.search(
        r'\b(?:quan|q\.?)\s*\d{1,2}\s*(?:[/–-]|va|hoac)\s*\d', title
    )
    other_named = re.search(r'\b(?:quan|huyen)\s+(?:[a-z]+\s+[a-z]+)\b', title)
    if (len(set(numbered)) == 1 and not ambiguous and not other_named
            and not re.search(nearby, title)):
        accepted.add(f'Quận {numbered[0]}')
    if ambiguous:
        return pd.NA
    if contextual:
        accepted.add(contextual[0])
    for text in (title, description):
        for clause in re.split(r'[\n;!?]|\.\s+', normalize_text(text)):
            if re.search(nearby, clause) or re.search(r'\b(?:quan|q\.?)\s*\d{1,2}\s*[/–-]\s*\d', clause):
                continue
            for match in re.finditer(rf'\b(?:phuong|xa|p\.)\s*[^,;]{{1,38}},\s*(quan|huyen|q\.)\s*({named})\b', clause):
                kind = 'Quận' if match[1] in {'quan', 'q.'} else 'Huyện'
                accepted.add(normalize_district(f'{kind} {match[2]}'))
    accepted = {value for value in accepted if pd.notna(value)}
    return next(iter(accepted)) if len(accepted) == 1 else pd.NA



def review_ward_address(frame):
    """Đối chiếu trường phường với khối địa chỉ đầu, không xác minh địa chỉ thực tế."""
    rows = []
    for row in frame.itertuples():
        raw = re.sub(r'\s*Lưu tin.*$', '', row.location_raw).strip() if isinstance(row.location_raw,str) else ''
        new_block, old_block = split_dual_address(raw)
        parsed = parse_location(new_block)[1]
        given_key, parsed_key = ward_key(row.ward_new), ward_key(parsed)
        explicit_wards = {ward_key(part.strip()) for part in new_block.split(',')
                          if normalize_text(part.strip()).startswith(('phuong ', 'xa '))}
        multi = 'nhiều tên phường/xã' in str(row.data_issues)
        if not given_key:
            outcome = 'Thiếu phường'
        elif len(explicit_wards) > 1:
            outcome = 'Cần rà: nhiều phường trong khối đầu'
        elif not parsed_key or given_key != parsed_key:
            outcome = 'Cần rà: chưa khớp khối đầu'
        elif multi and old_block:
            outcome = 'Có cũ/mới; phường khớp khối đầu'
        elif multi:
            outcome = 'Có cảnh báo; chưa tách được hai khối'
        else:
            outcome = 'Phường khớp khối đầu, không cảnh báo'
        rows.append([row.id,row.source,multi,outcome,new_block,old_block,row.ward_new])
    return pd.DataFrame(rows, columns=['id','source','multiple_ward_warning',
                        'address_check','first_block','second_block','ward_new'])


def missing_by_source(frame, fields):
    """Tỷ lệ thiếu trên phần có áp dụng; loại đất khỏi mẫu số phòng/tầng."""
    rows = []
    land = frame.property_family.eq('Đất ở') | frame.property_family.eq('Đất nông nghiệp')
    for source, part in frame.groupby('source'):
        for field in fields:
            applicable = (~land.loc[part.index] if field in ['bedrooms', 'bathrooms', 'floors']
                          else pd.Series(True, index=part.index))
            values = part.loc[applicable, field]
            rows.append({'source': source, 'field': field, 'n_applicable': len(values),
                         'not_applicable': int((~applicable).sum()),
                         'missing_pct': missing_information(values).mean() * 100})
    return pd.DataFrame(rows, columns=['source', 'field', 'n_applicable', 'not_applicable', 'missing_pct'])


def segmented_iqr(frame, field, log_scale=False):
    """Hàng rào Tukey 1,5×IQR theo loại hình trên mẫu giá bán; không xóa dòng."""
    values = pd.to_numeric(frame[field], errors='coerce')
    if log_scale:
        values = np.log(values.where(values.gt(0)))
    grouped = values.groupby(frame.property_family)
    summary = grouped.agg(n='count', q1=lambda s: s.quantile(.25),
                          q3=lambda s: s.quantile(.75))
    summary['iqr'] = summary.q3 - summary.q1
    summary['usable'] = summary.n.ge(MIN_IQR_N) & summary.iqr.gt(0)
    summary['lower'] = summary.q1 - 1.5 * summary.iqr
    if not log_scale:
        summary['lower'] = summary.lower.clip(lower=0)
    summary['upper'] = summary.q3 + 1.5 * summary.iqr
    lower = frame.property_family.map(summary.lower)
    upper = frame.property_family.map(summary.upper)
    usable = frame.property_family.map(summary.usable).fillna(False)
    flagged = (usable & frame[field].notna()
               & (values.lt(lower) | values.gt(upper)))
    summary['flagged_n'] = flagged.groupby(frame.property_family).sum()
    summary['flagged_pct'] = summary.flagged_n.div(summary.n).mul(100)
    return flagged, summary



def compare_sale_samples(working, strict_sale, expansion, expanded_sale):
    comparison_rows = []
    for label, mask in [('Tiêu đề/URL', strict_sale), ('Chỉ khớp listing', expansion),
                        ('Mẫu mở rộng', expanded_sale)]:
        table = working.loc[mask].groupby(['source', 'property_family']).agg(
            n=('id', 'size'), median_billion=('price_vnd', lambda x: x.median()/1e9),
            median_area=('area_m2', 'median'),
            median_ppm=('price_per_m2_vnd', lambda x: x.median()/1e6),
            n_ppm=('price_per_m2_vnd', 'count'),
        ).reset_index()
        table.insert(0, 'Mẫu', label)
        comparison_rows.append(table)
    return pd.concat(comparison_rows, ignore_index=True)


def duplicate_groups(frame, ward_review, near_pairs=None):
    """Gom cả hai phía của khóa nghi trùng thành cụm; notebook mô hình hóa chia tập theo cụm này."""
    parent = {idx: idx for idx in frame.index}

    def find(idx):
        while parent[idx] != idx:
            parent[idx] = parent[parent[idx]]
            idx = parent[idx]
        return idx

    content_columns = ['title', 'price_text', 'area_text', 'location_raw']
    parts = frame[content_columns].map(normalize_text)
    complete = parts.ne('').all(axis=1)
    content_key = pd.Series(list(map(tuple, parts.to_numpy())), index=frame.index)
    cross_parts = pd.DataFrame({
        'price': frame.price_vnd.div(1e6).round(), 'area': frame.area_m2.round(1),
        'province': frame.province_new.map(normalize_text),
        'ward': frame.ward_new.map(normalize_text),
    }, index=frame.index)
    ward_consistent_ids = set(ward_review.loc[ward_review.address_check.isin([
        'Phường khớp khối đầu, không cảnh báo', 'Có cũ/mới; phường khớp khối đầu']), 'id'])
    valid_cross = (frame.id.isin(ward_consistent_ids) & cross_parts[['price', 'area']].notna().all(axis=1)
                   & cross_parts.province.ne('') & cross_parts.ward.ne(''))
    cross_key = pd.Series(list(map(tuple, cross_parts.to_numpy())), index=frame.index)
    cross_sources = frame.source.groupby(cross_key).transform('nunique')
    grouping_keys = [(content_key, complete), (cross_key, valid_cross & cross_sources.gt(1))]
    # Áp dụng cả khóa đối chiếu liên nguồn dùng trong bước chuẩn hóa.
    for key in comparison_keys(frame):
        mixed_source = frame.source.groupby(key).transform('nunique').gt(1)
        grouping_keys.append((key, key.notna() & mixed_source))

    for keys, valid in grouping_keys:
        seen = {}
        for idx, key in keys.loc[valid].items():
            if key in seen:
                first, second = find(idx), find(seen[key])
                if first != second:
                    parent[max(first, second)] = min(first, second)
            else:
                seen[key] = idx
    if near_pairs is not None:
        for left, right in near_pairs[['left', 'right']].itertuples(index=False, name=None):
            first, second = find(left), find(right)
            if first != second:
                parent[max(first, second)] = min(first, second)
    return pd.Series([f'group_{frame.loc[find(idx), "id"]}' for idx in frame.index],
                     index=frame.index, dtype='string')


def add_room_missing_flags(frame):
    """Giữ dấu thiếu trước điền; ngoài loại hình có ý nghĩa số phòng để NA."""
    result = frame.copy()
    allowed = result.property_family.isin(ROOM_FAMILIES)
    for field in ['bedrooms', 'bathrooms']:
        result[field + '_missing'] = result[field].isna().astype('boolean').where(allowed, pd.NA)
    return result



def prepare_candidates(cleaned, working, audit, ward_review, original_price,
                       old_eligible, sale_signal, expanded_sale, price_review_mask):
    """Tạo tập ứng viên và giữ dấu vết rà giá, địa bàn, cụm nghi trùng."""
    audit = audit.copy()
    cleaned = add_room_missing_flags(cleaned)
    cleaned['log_area_m2'] = np.log1p(cleaned.area_m2)
    ward_review_ids = set(ward_review.loc[ward_review.address_check.str.startswith('Cần rà:'),'id'])
    ward_review_mask = audit.id.isin(ward_review_ids)
    audit.loc[ward_review_mask, 'audit_flags'] = (
        audit.loc[ward_review_mask, 'audit_flags'] + ';ward_address_needs_review'
    ).str.strip(';')
    # Gom cụm một lượt để tin nghi trùng giữa các website cùng phía khi chia tập.
    grouping_frame = working.assign(price_vnd=original_price)
    previous_groups = duplicate_groups(grouping_frame, ward_review)
    pairs = near_text_pairs(working.loc[cleaned.index])
    audit['entity_group'] = duplicate_groups(grouping_frame, ward_review, pairs)
    left, right = pairs.left, pairs.right
    pairs = pairs.assign(
        id_left=working.id.reindex(left).to_numpy(), id_right=working.id.reindex(right).to_numpy(),
        source_left=working.source.reindex(left).to_numpy(), source_right=working.source.reindex(right).to_numpy(),
        matched_before=previous_groups.reindex(left).to_numpy() == previous_groups.reindex(right).to_numpy(),
    ).drop(columns=['left', 'right'])
    candidate_columns = [
        'id', 'source', 'url', 'property_type_group', 'property_family',
        'district', 'ward_new', 'area_m2', 'log_area_m2', 'bedrooms',
        'bathrooms', 'floors', *MISSING_INDICATORS, 'legal_status_group', 'listing_status', 'price_vnd',
    ]
    candidates = cleaned.loc[old_eligible.loc[cleaned.index], candidate_columns].copy()
    candidates.loc[candidates.id.isin(ward_review_ids), 'ward_new'] = pd.NA
    candidates['sale_sample_tier'] = np.where(
        sale_signal.loc[candidates.index], 'title_or_url', 'listing_snapshot_only',
    )
    candidates['entity_group'] = audit.loc[candidates.index, 'entity_group']
    listing_text = working.title.fillna('') + '\n' + working.description.fillna('')
    normalized = listing_text.loc[candidates.index].map(normalize_text)
    house = candidates.property_family.eq('Nhà thấp tầng')
    candidates = candidates.join(listing_text_features(normalized, house))
    candidates['monthly_rent_vnd'] = [
        extract_monthly_rent(title, description)
        for title, description in working.loc[candidates.index, ['title', 'description']].itertuples(index=False, name=None)
    ]
    candidates['rent_missing'] = candidates.monthly_rent_vnd.isna()
    candidates['district_enriched'] = candidates.district.copy()
    missing_district = missing_information(candidates.district)
    for index in candidates.index[missing_district]:
        row = working.loc[index]
        recovered = text_district(row.title, row.description)
        if pd.notna(recovered):
            candidates.loc[index, 'district_enriched'] = recovered
    review_candidates = candidates.loc[price_review_mask.loc[candidates.index]].copy()
    review_candidates['price_vnd'] = original_price.loc[review_candidates.index]
    candidates = candidates.loc[expanded_sale.loc[candidates.index]].copy()
    recovered_ids = candidates.index[missing_district.loc[candidates.index] & ~missing_information(candidates.district_enriched)]
    audit['district_recovered_from_text'] = audit.index.isin(recovered_ids)
    audit['district_recovery_value'] = candidates.district_enriched.where(
        candidates.index.isin(recovered_ids)
    )
    return cleaned, candidates, review_candidates, audit, ward_review_ids, recovered_ids, pairs

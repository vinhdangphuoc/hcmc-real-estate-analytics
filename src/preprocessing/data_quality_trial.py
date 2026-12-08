"""Sàng lọc bằng chứng trong mô tả để thử nghiệm chất lượng tập huấn luyện."""

import re

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from src.preprocessing.cleaning import RULES, normalize_text, parse_area, parse_price_details

_AREA = r'(?<![\d.,])(\d+(?:[.,]\d{1,2})?)\s*(m2|m²|m\^2|ha)(?!\w)'
_AREA_LABEL = r'(?<!\w)(?:dien tich(?: dat| lo dat| su dung| thong thuy| tim tuong)?|dt)\s*[:=]?\s*'
_AMOUNT = r'(\d+(?:[.,]\d{1,2})?)\s*(ty|trieu)\b'
_PRICE_LABEL = r'(?<!\w)gia\s+(?:rao\s+)?ban\s*[:=]?\s*'
_RENT = r'(?m)^\s*[-+•*]*\s*(?:chinh chu\s+|can\s+)?cho thue\b'
_SALE = r'\b(?:can ban|ban gap|gia ban|rao ban|can chuyen nhuong|chu can ban)\b'
_PACKAGE = (
    r'\b(?:chuyen nhuong|ban)\s+ca\s+day\s+(?:nha|tro)\b'
    # Dạng không dấu “ban co phan” có thể là địa danh “Bàn Cờ, Phan…”.
    r'|\b(?:chuyen nhuong\s+(?:toan bo\s+)?|ban\s+toan bo\s+)co phan\b'
    r'|\b(?:chuyen nhuong|ban)\s+(?:nguyen|toan bo)\s+du an\b'
)
_UNCERTAIN = r'\b(?:gia tu|dat coc|tra truoc|gia moi|moi can|moi lo|tra gop|gia du kien)\b'
_PRICE_SUFFIX = r'\s*(?:/|moi\s+|\d|(?:den|tro len|ty|trieu|nghin|dong)\b)'
_AREA_SUFFIX = r'\s*(?:(?:-|–|—|den|toi)\s*\d|/)'



def _first_match(pattern, text):
    match = re.search(pattern, text)
    return match[0].strip() if match else ''


def _description_numbers(text):
    """Đề xuất khi có nhãn rõ và các giá trị trong mô tả nhất quán."""
    areas = list(re.finditer(_AREA, text))
    area = np.nan
    area_evidence = ''
    if areas and not any(re.match(_AREA_SUFFIX, text[m.end():]) for m in areas):
        values = [parse_area(f'{m[1]} {m[2]}') for m in areas]
        direct = re.search(_AREA_LABEL + _AREA, text)
        if direct and all(np.isfinite(values)) and len(set(values)) == 1:
            if RULES['AREA_MIN'] <= values[0] <= RULES['AREA_MAX']:
                area, area_evidence = values[0], direct[0]

    price = np.nan
    price_evidence = ''
    prices = list(re.finditer(_AMOUNT, text))
    direct = re.search(_PRICE_LABEL + _AMOUNT, text)
    if direct and len(prices) == 1 and not re.search(_UNCERTAIN, text):
        if not re.match(_PRICE_SUFFIX, text[direct.end():]):
            value, *_ = parse_price_details(f'{direct[1]} {direct[2]}')
            if RULES['PRICE_MIN'] <= value <= RULES['PRICE_MAX']:
                price, price_evidence = value, direct[0]
    return area, area_evidence, price, price_evidence


def _typed_area(text, label):
    """Chỉ giữ diện tích đất hoặc sử dụng khi mô tả ghi rõ loại và đơn vị."""
    matches = list(re.finditer(label + r'\s*[:=]?\s*' + _AREA, text))
    if not matches or any(re.match(_AREA_SUFFIX, text[m.end():]) for m in matches):
        return np.nan
    values = {parse_area(f'{m[1]} {m[2]}') for m in matches}
    if len(values) == 1 and RULES['AREA_MIN'] <= (value := values.pop()) <= RULES['AREA_MAX']:
        return value
    return np.nan


def screen_descriptions(cleaned):
    """Lưu đề xuất và cờ rà soát. Các đề xuất chưa phải nhãn đã xác minh."""
    rows = []
    for row in cleaned.itertuples(index=False):
        description = normalize_text(row.description)
        title = normalize_text(row.title)
        sale = _first_match(_SALE, description)
        rent = _first_match(_RENT, description)
        package = _first_match(_PACKAGE, title) or _first_match(_PACKAGE, description)
        area, area_evidence, price, price_evidence = _description_numbers(description)
        rows.append((row.id, row.source, sale, rent, package,
                     area if pd.isna(row.area_m2) else np.nan,
                     area_evidence if pd.isna(row.area_m2) else '',
                     price if pd.isna(row.price_vnd) else np.nan,
                     price_evidence if pd.isna(row.price_vnd) else '',
                     _typed_area(description, r'\b(?:dien tich (?:dat|lo dat)|dt dat)\b'),
                     _typed_area(description, r'\b(?:dien tich|dt) su dung\b'),
                     bool(re.search(r'\b(?:mat tien|hem) (?:duong |pho )', description))))
    return pd.DataFrame(rows, columns=[
        'id', 'source', 'sale_signal_text', 'rent_signal_text', 'package_signal_text',
        'suggested_area_m2', 'area_evidence', 'suggested_price_vnd', 'price_evidence',
        'land_area_text_m2', 'usable_area_text_m2', 'road_context_signal',
    ]).set_index('id', verify_integrity=True)


def listing_review_sample(listing_only, seed=42):
    """Lấy tối đa 120 tin, chia lượt giữa các nguồn có dữ liệu."""
    shuffled = [part.sample(frac=1, random_state=seed).assign(_position=np.arange(len(part)))
                for _, part in listing_only.groupby('source')]
    if not shuffled:
        return listing_only
    return pd.concat(shuffled).sort_values('_position', kind='stable').head(120).drop(columns='_position')


def quality_review_queue(cleaned, candidates, model_train, oof, keep_ids=()):
    """Gộp mẫu kiểm tra và bằng chứng vào một bảng, không xuất mô tả hay liên hệ.

    ``keep_ids`` giữ lại các tin đã có nhận xét rà thủ công từ lần chạy trước,
    kể cả khi mẫu ngẫu nhiên hoặc sai số ngoài fold của lần chạy mới không chọn lại tin đó.
    """
    signals = screen_descriptions(cleaned)
    listing = candidates.loc[candidates.sale_sample_tier.eq('listing_snapshot_only'), ['id', 'source']]
    listing = listing.set_index('id').join(signals.drop(columns='source'))
    trial_flags = signals[['sale_signal_text', 'rent_signal_text', 'package_signal_text']].ne('')
    listing_sample = listing_review_sample(listing)
    errors = oof.assign(
        absolute_error_billion=lambda d: (d.actual_billion - d.predicted_billion).abs(),
        relative_error=lambda d: d.absolute_error_billion / d.actual_billion,
    ).set_index('id', verify_integrity=True)
    high_absolute = errors.nlargest(60, 'absolute_error_billion').index
    high_relative = errors.drop(high_absolute).nlargest(40, 'relative_error').index
    rest = errors.drop(high_absolute.union(high_relative))
    random_ids = rest.sample(n=min(20, len(rest)), random_state=42).index
    # Hai tỷ lệ dùng để ưu tiên rà cụm, không tự sửa hoặc gộp giá.
    grouped = model_train.groupby('entity_group').agg(
        n=('id', 'size'), min_price=('price_vnd', 'min'), max_price=('price_vnd', 'max'),
        min_area=('area_m2', 'min'), max_area=('area_m2', 'max'),
    )
    conflicts = grouped.loc[grouped.n.gt(1) & (
        grouped.max_price.div(grouped.min_price).ge(1.5)
        | grouped.max_area.div(grouped.min_area).ge(1.25)
    )].sort_values('n', ascending=False).head(20)
    suspect_members = model_train.loc[model_train.entity_group.isin(conflicts.index), 'id']
    reasons = pd.DataFrame({
        'listing_sample': signals.index.isin(listing_sample.index),
        'oof_high_absolute': signals.index.isin(high_absolute),
        'oof_high_relative': signals.index.isin(high_relative),
        'oof_random_control': signals.index.isin(random_ids),
        'cluster_to_review': signals.index.isin(suspect_members),
        'description_numeric_candidate': signals[['suggested_area_m2', 'suggested_price_vnd']].notna().any(axis=1),
        'package_to_review': trial_flags.package_signal_text,
        'prior_review': signals.index.isin(list(keep_ids)),
    }, index=signals.index)
    listed = reasons.loc[reasons.any(axis=1)]
    queue = signals.loc[listed.index].join(listed).join(errors)
    queue = queue.join(cleaned.set_index('id')[['price_vnd', 'area_m2']])
    queue['entity_group_train'] = queue.index.map(model_train.set_index('id').entity_group)
    for field in ['review_transaction', 'review_scope', 'review_decision', 'review_evidence']:
        queue[field] = ''
    return queue.reset_index(), listing, listing_sample, conflicts


def trial_predictions(estimator, fit_configuration, model_features, target, folds, strict_mask, rounds):
    """So sánh mẫu mở rộng và mẫu có tín hiệu bán trên cùng dòng validation."""
    def run_fold(fold, train, valid):
        part = pd.DataFrame({'fold': fold, 'actual_billion': target[valid]}, index=valid)
        for name, fit_rows in [('expanded', train), ('strict', train[strict_mask[train]])]:
            model, _ = fit_configuration(estimator, model_features.iloc[fit_rows],
                                         target[fit_rows], rounds=rounds)
            part[name] = np.maximum(model.predict(model_features.iloc[valid]), 0)
            part[f'train_count_{name}'] = len(fit_rows)
        return part

    parts = Parallel(n_jobs=3, prefer='threads')(
        delayed(run_fold)(fold, train, valid) for fold, (train, valid) in enumerate(folds, 1)
    )
    return pd.concat(parts, verify_integrity=True)

"""Mốc giá rao theo tin tương đồng trong dữ liệu huấn luyện."""

import numpy as np
import pandas as pd


def comparable_price(train, query, *, min_count=5, max_count=15, area_ratio=1.5):
    """Trả giá theo tỷ đồng, cấp đối chiếu và số tin dùng cho mỗi dự đoán.

    Train và query dùng cùng schema địa bàn, loại hình và diện tích.
    Chỉ train có nhãn price_vnd. Quận được dùng để phân biệt tên phường.
    """
    train = train[['property_family', 'district_enriched', 'ward_new', 'area_m2', 'price_vnd']].copy()
    query = query[['property_family', 'district_enriched', 'ward_new', 'area_m2']].copy()
    for column in ('district_enriched', 'ward_new'):
        for frame in (train, query):
            frame[column] = frame[column].astype('string').str.strip().str.casefold().replace('', pd.NA)

    train['log_area'] = np.log(train.area_m2)
    train['unit_price'] = train.price_vnd / train.area_m2 / 1e9
    levels = [
        ('Phường + quận', ['property_family', 'district_enriched', 'ward_new']),
        ('Quận', ['property_family', 'district_enriched']),
        ('Loại hình', ['property_family']),
    ]
    groups = [
        {key: group[['log_area', 'unit_price']].to_numpy()
         for key, group in train.groupby(keys, sort=False, observed=True)}
        for _, keys in levels
    ]
    limit = np.log(area_ratio)
    rows = []
    for family, district, ward, area in query.itertuples(index=False, name=None):
        keys = [(family, district, ward), (family, district), (family,)]
        log_area = np.log(area)
        result = None
        for (level, _), by_key, key in zip(levels, groups, keys):
            if any(pd.isna(value) for value in key) or key not in by_key:
                continue
            data = by_key[key]
            distance = np.abs(data[:, 0] - log_area)
            near = np.flatnonzero(distance <= limit)
            if len(near) >= min_count:
                chosen = near[np.argsort(distance[near], kind='stable')[:max_count]]
                result = (float(np.median(data[chosen, 1]) * area), level, len(chosen))
                break
        if result is None:
            result = (float(train.price_vnd.median() / 1e9), 'Trung vị chung', len(train))
        rows.append(result)

    return pd.DataFrame(rows, columns=['prediction', 'match_level', 'match_count'], index=query.index)

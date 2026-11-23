"""Tìm cặp tin gần trùng để giữ cùng phía khi chia tập."""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from src.modeling.text_features import listing_documents
from src.preprocessing.cleaning import normalize_text


def near_text_pairs(frame):
    """Ghép văn bản đủ dài, cùng loại và địa bàn, diện tích gần nhau."""
    documents = listing_documents(frame.title, frame.description)
    ward = frame.ward_new.map(normalize_text)
    district = frame.district.map(normalize_text)
    unknown = {'', 'khong xac dinh', 'khac / khong xac dinh'}
    location = district.where(~district.isin(unknown), ward)
    eligible = (
        documents.str.split().str.len().ge(20)
        & ~location.isin(unknown) & frame.area_m2.gt(0)
        & frame.property_family.isin(['Nhà thấp tầng', 'Đất ở', 'Căn hộ'])
    )
    subset = frame.loc[eligible]
    columns = ['left', 'right', 'cosine']
    if subset.empty:
        return pd.DataFrame(columns=columns)
    vectors = TfidfVectorizer(ngram_range=(2, 2), min_df=1).fit_transform(documents.loc[eligible])
    areas = subset.area_m2.to_numpy()
    indices = subset.index.to_numpy()
    rows = []
    blocks = subset.groupby([subset.property_family, location.loc[eligible]]).indices
    for positions in blocks.values():
        block = vectors[positions]
        for start in range(0, len(positions), 128):
            batch = (block[start:start + 128] @ block.T).tocoo()
            first = positions[batch.row + start]
            second = positions[batch.col]
            good = (
                (first < second) & (batch.data >= .90)
                & (np.abs(areas[first] - areas[second]) <= .05 * np.minimum(areas[first], areas[second]))
            )
            rows.extend(zip(indices[first[good]], indices[second[good]], batch.data[good]))
    return pd.DataFrame(rows, columns=columns)

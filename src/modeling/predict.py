"""Nạp mô hình đã huấn luyện để ước tính giá rao từ dữ liệu nhập tay."""

import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import joblib
import numpy as np
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from src.modeling.price_model import prepare_form_features, prepare_model_features
from src.modeling.text_features import listing_documents
from src.preprocessing.analysis_data import text_district
from src.preprocessing.cleaning import (
    extract_monthly_rent, listing_text_features, normalize_district, normalize_text,
)


ARTIFACT = Path(__file__).resolve().parents[2] / 'artifacts' / 'price_model.joblib'


def save_price_model(model, name, path=ARTIFACT, *, input_mode="listing"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        joblib.dump({'model': model, 'name': name, 'sklearn': sklearn.__version__,
                     'input_mode': input_mode}, temporary, compress=3)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def listing_features(listing, *, input_mode="listing"):
    """Nhận nhãn loại hình, phường, nguồn và pháp lý theo quy ước của dữ liệu đã chuẩn hóa."""
    area = float(listing['area_m2'])
    if not np.isfinite(area) or area <= 0:
        raise ValueError('Diện tích phải là số hữu hạn lớn hơn 0.')
    district = normalize_district(listing['district']) if listing.get('district') else np.nan
    frame = pd.DataFrame([{
        'log_area_m2': np.log1p(area),
        'property_family': listing['property_family'],
        'source': listing.get('source'),
        'ward_new': listing.get('ward_new'),
        'district': district,
        'legal_status_group': listing.get('legal_status_group'),
        **{column: listing.get(column) for column in ('bedrooms', 'bathrooms', 'floors')},
    }])
    rooms = ['bedrooms', 'bathrooms', 'floors']
    frame[rooms] = frame[rooms].apply(pd.to_numeric)
    if input_mode == 'form':
        return prepare_form_features(frame)
    title, description = listing.get('title') or '', listing.get('description') or ''
    rent = listing.get('monthly_rent_vnd')
    if rent is None:
        rent = extract_monthly_rent(title, description)
    frame['district_enriched'] = district if pd.notna(district) else text_district(title, description)
    frame['monthly_rent_vnd'] = rent
    frame['rent_missing'] = pd.isna(rent)
    normalized = pd.Series([normalize_text(title + '\n' + description)])
    frame = frame.join(listing_text_features(normalized, frame.property_family.eq('Nhà thấp tầng')))
    documents = listing_documents(pd.Series([title]), pd.Series([description]))
    return prepare_model_features(frame, documents)


def predict_price(listing, path=ARTIFACT):
    """Trả về giá ước tính bằng tỷ đồng. Chỉ nạp artifact từ nguồn tin cậy."""
    bundle = joblib.load(path)
    with threadpool_limits(limits=1):
        features = listing_features(listing, input_mode=bundle.get('input_mode', 'listing'))
        estimate = bundle['model'].predict(features)[0]
    return float(max(estimate, 0))


def demo_listing():
    return {
        'area_m2': 326, 'property_family': 'Nhà thấp tầng', 'source': 'CafeLand',
        'ward_new': 'Tân Định', 'bedrooms': 5, 'bathrooms': 6, 'floors': 3,
        'legal_status_group': 'Đã có sổ (hồng/đỏ)',
    }


def main():
    parser = argparse.ArgumentParser(description='Ước tính giá rao bằng mô hình đã lưu.')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--demo', action='store_true')
    group.add_argument('--input', type=Path, help='Tệp JSON UTF-8 chứa thông tin căn nhà.')
    args = parser.parse_args()
    listing = demo_listing() if args.demo else json.loads(args.input.read_text(encoding='utf-8'))
    print(f'Ước tính giá rao: {predict_price(listing):.2f} tỷ đồng')


if __name__ == '__main__':
    main()

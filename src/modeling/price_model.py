"""Đặc trưng dùng chung cho huấn luyện và dự đoán giá rao."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.model_selection import GroupKFold

from src.modeling.text_features import fit_text_ridge


def prepare_model_features(frame, documents):
    """Tạo trạng thái theo loại hình từ dữ liệu có tại thời điểm dự đoán."""
    numeric = ['log_area_m2', 'bedrooms', 'bathrooms', 'floors']
    categorical = ['property_family', 'ward_new', 'district', 'legal_status_group', 'source']
    features = frame[numeric + categorical + TEXT_FEATURES + RENT_FEATURES + ['district_enriched']].copy()
    features['monthly_rent_vnd'] = pd.to_numeric(features.monthly_rent_vnd, errors='coerce')
    features['rent_missing'] = features.monthly_rent_vnd.isna().astype(float)
    features['monthly_rent_vnd'] = np.log1p(features.monthly_rent_vnd / 1e6)
    if 'entity_group' in frame:
        features['_group'] = frame.entity_group.to_numpy()
    features['_masked_text'] = documents.to_numpy()
    low_rise = features.property_family.eq('Nhà thấp tầng')
    residential = features.property_family.isin(['Nhà thấp tầng', 'Căn hộ'])
    for column, applies in [('bedrooms', residential), ('bathrooms', residential), ('floors', low_rise)]:
        values = features[column]
        features[f'{column}_state'] = np.select(
            [~applies, values.isna()], ['Không áp dụng', 'Thiếu'], default='Có dữ liệu'
        )
        features[column] = values.where(applies)
    for column in [*categorical, *TEXT_FLAGS, 'district_enriched']:
        features[column] = features[column].astype('object').where(features[column].notna(), np.nan)
    return features

TEXT_FLAGS = ['text_frontage', 'text_alley', 'text_corner']
TEXT_FEATURES = [*TEXT_FLAGS, 'text_width_m']
RENT_FEATURES = ['monthly_rent_vnd', 'rent_missing']
UNIT_ENCODING = ['ward_unit_prior', 'district_unit_prior']
# log(giá tham chiếu, tỷ) = log(đơn giá tham chiếu theo phường) + log(diện tích).
PRICE_PRIOR = ['ward_price_prior']


class GroupedUnitPriceRegressor(RegressorMixin, BaseEstimator):
    """Tạo đặc trưng học từ giá ngoài cụm cho đơn giá địa bàn và điểm văn bản.

    ``price_prior=True`` thêm log giá tham chiếu = log đơn giá phường + log diện
    tích, để cây không phải tự học phép cộng này. Đặc trưng dùng cùng bảng tra
    ngoài cụm với hai mã hóa đơn giá. Notebook mô hình hóa chỉ dùng biến thể này
    trong bảng độ nhạy cấu hình Boosting.
    """

    def __init__(self, estimator, use_text=False, price_prior=False):
        self.estimator = estimator
        self.use_text = use_text
        self.price_prior = price_prior

    def _learn(self, frame, y):
        log_unit = np.log(y) - np.log(np.expm1(frame.log_area_m2.to_numpy()))
        evidence = frame[['property_family', 'district_enriched', 'ward_new']].assign(unit=log_unit)
        prior = float(np.mean(log_unit))
        district = evidence.groupby(['property_family', 'district_enriched']).unit.agg(['mean', 'count'])
        ward = evidence.groupby(['property_family', 'district_enriched', 'ward_new']).unit.agg(['mean', 'count'])
        text_model = fit_text_ridge(frame._masked_text, y) if self.use_text else None
        return prior, district, ward, text_model


    @staticmethod
    def _encode(frame, tables):
        prior, district, ward, text_model = tables
        # Trọng số 15 kéo trung bình vùng ít mẫu về mức tham chiếu của cấp rộng hơn.
        d = district.reindex(pd.MultiIndex.from_frame(frame[['property_family', 'district_enriched']]))
        d_count = d['count'].fillna(0).to_numpy()
        d_value = (d['mean'].fillna(prior).to_numpy() * d_count + 15 * prior) / (d_count + 15)
        w = ward.reindex(pd.MultiIndex.from_frame(frame[['property_family', 'district_enriched', 'ward_new']]))
        w_count = w['count'].fillna(0).to_numpy()
        w_value = (w['mean'].fillna(prior).to_numpy() * w_count + 15 * d_value) / (w_count + 15)
        columns = [w_value, d_value]
        if text_model is not None:
            columns.append(text_model.predict(frame._masked_text))
        return np.column_stack(columns)

    def _augment(self, frame, encoded):
        columns = [*UNIT_ENCODING, 'text_pred'] if self.use_text else UNIT_ENCODING
        frame = frame.assign(**dict(zip(columns, encoded.T, strict=True)))
        if getattr(self, 'price_prior', False):
            area = np.expm1(frame.log_area_m2.to_numpy())
            frame = frame.assign(ward_price_prior=frame.ward_unit_prior.to_numpy() + np.log(area))
        return frame

    def _training_features(self, X, y):
        y = np.asarray(y)
        groups = X['_group'].to_numpy()
        folds = min(5, pd.Series(groups).nunique())
        if folds < 2:
            raise ValueError('Cần ít nhất hai cụm để tính mã hóa ngoài fold.')
        encoded = np.empty((len(X), len(UNIT_ENCODING) + self.use_text))
        for train, valid in GroupKFold(n_splits=folds).split(X, y, groups=groups):
            assert set(groups[train]).isdisjoint(groups[valid])
            encoded[valid] = self._encode(X.iloc[valid], self._learn(X.iloc[train], y[train]))
        assert np.isfinite(encoded).all()
        return self._augment(X, encoded)

    def fit(self, X, y, measure_train=False):
        self.tables_ = self._learn(X, y)
        train_features = self._training_features(X, y)
        self.estimator_ = clone(self.estimator).fit(train_features, y)
        if measure_train:
            self.train_prediction_ = self.estimator_.predict(train_features)
        return self

    def predict(self, X):
        return self.estimator_.predict(self._augment(X, self._encode(X, self.tables_)))


FORM_COLUMNS = [
    'log_area_m2', 'bedrooms', 'bathrooms', 'floors', 'property_family',
    'ward_new', 'district_enriched', 'legal_status_group', 'source',
    'bedrooms_state', 'bathrooms_state', 'floors_state',
]


def prepare_form_features(frame):
    """Dùng quận từ địa chỉ và cùng quy tắc xử lý phòng, tầng khi train và dự đoán."""
    structured = frame.assign(
        district_enriched=frame.district, monthly_rent_vnd=np.nan, rent_missing=True,
        text_frontage='False', text_alley='False', text_corner='False', text_width_m=np.nan,
    )
    return prepare_model_features(structured, pd.Series('', index=frame.index))

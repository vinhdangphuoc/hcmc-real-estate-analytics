"""Che thông tin giá trước khi học biểu diễn văn bản tin đăng."""

import re
import unicodedata

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline


def _pattern(expression):
    return re.compile(unicodedata.normalize('NFC', expression))


CURRENCY = (
    r'tỷ|tỉ|ty|ti|triệu|trieu|tr|mil|million|billion|bn|m|nghìn|ngàn|nghin|ngan|k|củ|cu|lít|lit|'
    r'xị|xi|chai|tỏi|toi|vnd|vnđ|usd|eur|đồng|dong|đ|₫|\$|€|t'
)
AMOUNT = _pattern(rf'(?<!\d)\d+(?:[.,\s]\d+)*\s*(?:{CURRENCY})(?![^\W\d_])(?:\d+)?')
PRICE_WORDS = _pattern(rf'(?<!\w)(?:{CURRENCY}|giá|gia|price)(?!\w)')
NUMBER_WORDS = _pattern(
    r'\b(?:không|một|mốt|hai|ba|bốn|tư|năm|lăm|sáu|bảy|bẩy|tám|chín|'
    r'mười|mươi|trăm|linh|lẻ|rưỡi|ruoi|mot|bon|lam|sau|bay|tam|chin|muoi|tram|le|nghin|ngan)\b'
)
CONTACTS = _pattern(r'https?://\S+|www\.\S+|[\w.+-]+@[\w.-]+\.\w+')
# Giữ từ "nam", "tu" trong địa danh/câu thường, che khi có ngữ cảnh số.
UNACCENTED_AMOUNT = _pattern(
    rf'\b(?:khong|mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin|muoi|tram|linh|le)'
    rf'(?:\s+(?:khong|mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin|muoi|tram|linh|le))*'
    rf'\s+(?:{CURRENCY})(?!\w)'
)
DIGITS = _pattern(r'[\d²³¹⁰⁴⁵⁶⁷⁸⁹]+')
SEPARATOR = _pattern(r'[\W_]+')


def mask_listing_text(text):
    """Bỏ lượng tiền, đơn vị, từ chỉ số và thông tin liên hệ dạng số."""
    text = unicodedata.normalize('NFC', text).casefold()
    for pattern in (CONTACTS, AMOUNT, UNACCENTED_AMOUNT, DIGITS, PRICE_WORDS, NUMBER_WORDS):
        text = pattern.sub(' ', text)
    # Lượt sau xử lý các đơn vị dính với chữ số ở cả hai phía.
    text = PRICE_WORDS.sub(' ', SEPARATOR.sub(' ', text))
    return ' '.join(text.split())


def listing_documents(title, description):
    documents = title.fillna('').astype(str) + '\n' + description.fillna('').astype(str)
    return documents.map(mask_listing_text)


def fit_text_ridge(documents, prices):
    """Học từ vựng, IDF và Ridge chỉ từ các tin được truyền vào."""
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=5, max_features=60_000,
                        sublinear_tf=True, dtype=np.float64),
        Ridge(alpha=2, solver='lsqr', tol=1e-5),
    )
    return model.fit(documents, np.log1p(prices))


def text_coefficients(model, n=10):
    terms = model.named_steps['tfidfvectorizer'].get_feature_names_out()
    coefficients = model.named_steps['ridge'].coef_
    order = np.argsort(coefficients)
    strongest = np.r_[order[:n], order[-n:][::-1]]
    return pd.DataFrame({'N-gram': terms[strongest], 'Hệ số Ridge': coefficients[strongest]})

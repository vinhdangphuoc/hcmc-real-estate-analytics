"""Điểm chạy chuẩn hóa: đọc raw, làm sạch, bổ sung, báo cáo và lưu processed."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

if __package__:
    from . import quality_report as quality
    from .cleaning import (
        OUTPUT_COLUMNS,
        RULES,
        apply_numeric_limits,
        clean_dataframe,
        load_raw_data,
        match_listing_snapshot,
        merge_description_features,
        normalize_text,
        standardize_times,
        ward_key,
    )
    from .data_dictionary import (
        build_data_dictionary,
        save_data_dictionary,
        write_excel,
    )
else:
    import quality_report as quality
    from cleaning import (
        OUTPUT_COLUMNS,
        RULES,
        apply_numeric_limits,
        clean_dataframe,
        load_raw_data,
        match_listing_snapshot,
        merge_description_features,
        normalize_text,
        standardize_times,
        ward_key,
    )
    from data_dictionary import build_data_dictionary, save_data_dictionary, write_excel

# File nằm ở <project>/src/preprocessing/standardize.py.
BASE_DIR = (
    Path(os.environ.get("PROJECT_ROOT", str(Path(__file__).resolve().parents[2])))
    .expanduser()
    .resolve()
)


DEFAULT_SOURCES = {
    "CafeLand": "cafeland",
    "Guland": "guland",
    "NhaDat24h": "nhadat24h",
}


def main(raw_files=None, base_dir=BASE_DIR, repeats=3):
    """Chuẩn hóa tin đăng, lập hồ sơ chất lượng và so sánh bốn định dạng."""
    if repeats not in (3, 4, 5):
        raise ValueError("Số lần đo phải từ 3 đến 5")
    base_dir = Path(base_dir).expanduser().resolve()
    tables_dir, processed = base_dir / "docs" / "tables", base_dir / "data" / "processed"
    tables_dir.mkdir(parents=True, exist_ok=True)
    if raw_files is None:
        raw_files = {
            source: base_dir / "data" / "raw" / folder / f"detail_{folder}.csv"
            for source, folder in DEFAULT_SOURCES.items()
        }
    raw = load_raw_data(raw_files)
    combined, before_frame, summary, evidence = standardize_sources(raw)
    temporal, time_examples = quality.time_reports(combined)
    combined = combined[OUTPUT_COLUMNS].copy()
    before = quality.data_quality_report(before_frame)
    comparison = quality.compare_before_after(before_frame, combined)
    overview = pd.DataFrame(
        [
            {
                "source": source,
                "rows": len(frame),
                "raw_columns": len(frame.columns) - 1,
                "input_file": Path(raw_files[source]).name,
                "nonempty_url": int(frame.url.notna().sum()),
            }
            for source, frame in raw.items()
        ]
    )
    _, listing_inventory = match_listing_snapshot(combined, base_dir)
    reports = {
        "Tong_quan": overview,
        "Doi_chieu_listing": listing_inventory,
        "Chat_luong_sau": quality.data_quality_report(combined),
        "Thoi_gian": temporal,
        "Mau_thoi_gian": time_examples,
        "Van_de_du_lieu": quality.quality_issue_report(combined),
        "Huong_xu_ly_EDA": quality.eda_action_report(combined),
        "Trung_lap": pd.DataFrame(
            quality.duplicate_summary(combined).items(), columns=["check", "count"]
        ),
        "Theo_nguon_loai": quality.quality_by_group(combined),
        "Chat_luong_raw": quality.raw_data_quality_report(raw),
        "Truoc_bo_sung": before,
        "So_sanh_truoc_sau": comparison,
        "Bo_sung_mo_ta": summary,
        "Bang_chung_bo_sung": evidence,
    }
    write_excel(reports, tables_dir / "data_quality_report.xlsx")
    evidence.to_csv(tables_dir / "extraction_evidence.csv", index=False, encoding="utf-8-sig")
    save_data_dictionary(build_data_dictionary(combined, RULES), tables_dir, RULES)
    print(
        f"Đã tổ chức {len(combined):,} dòng × {len(combined.columns)} cột; nguồn:\n{combined.source.value_counts()}",
        flush=True,
    )
    print("Tỷ lệ thiếu trước → sau khi bổ sung từ mô tả:", flush=True)
    for field, missing_before, missing_after, reduction, improvement in comparison.itertuples(
        index=False, name=None
    ):
        ratio = f"{improvement:.2%}" if pd.notna(improvement) else "không áp dụng"
        print(
            f"  {field}: {missing_before / len(combined):.2%} → "
            f"{missing_after / len(combined):.2%} "
            f"(giảm {reduction:,} ô; cải thiện {ratio})",
            flush=True,
        )
    quality.save_outputs(combined, processed, tables_dir, repeats)
    print(
        f"Hoàn tất: {int(summary.filled.sum()):,} ô được bổ sung, {int(summary.overwritten.sum())} ô ghi đè. Raw được giữ nguyên.",
        flush=True,
    )
    return combined


def match_key(frame, columns):
    """Chỉ tạo khóa đối chiếu khi tất cả thành phần hiện diện."""
    parts = frame[columns].astype("string")
    return pd.Series(
        list(parts.itertuples(index=False, name=None)), index=frame.index
    ).where(parts.notna().all(axis=1) & parts.ne("").all(axis=1))


def comparison_keys(frame):
    parts = pd.DataFrame({
        "title": frame.title.map(normalize_text).str.replace(r"\W+", " ", regex=True).str.strip(),
        "ward": frame.ward_new.map(ward_key),
        "district": frame.district.map(normalize_text),
        "price": frame.price_vnd.div(1e6).round().astype("Int64"),
        "area": frame.area_m2.round(1),
    }, index=frame.index)
    return (
        match_key(parts, ["ward", "district", "price", "area"]),
        match_key(parts, ["title", "area"]),
    )


def map_source_property_type(frame, titles):
    """Ưu tiên danh mục nguồn. Nhãn gộp cần từ khóa loại hình rõ trong tiêu đề."""
    group = frame.property_type_raw.map({
        "Nhà trong ngõ": "Nhà riêng / Nhà nguyên căn",
        "Nhà mặt phố": "Nhà mặt tiền",
        "Căn hộ chung cư": "Căn hộ chung cư",
        "Nhà biệt thự, liền kề": "Biệt thự",
        "Nhà trọ, phòng trọ": "Nhà trọ / Phòng trọ",
        "Nhà xưởng, mặt bằng, kho bãi": "Kho, nhà xưởng",
        "Văn phòng, TTTM, Cửa hàng, Kiot": "Văn phòng / Mặt bằng",
        "Đất nông nghiệp, đất vườn": "Đất nông nghiệp / Lâm nghiệp",
    }).astype("string")
    mixed = frame.property_type_raw.eq("Nhà đất thổ cư")
    land = titles.str.contains(r"\b(?:lo dat|nen dat|dat nen|dat tho cu|dat odt|ban dat)\b")
    house = titles.str.contains(r"\b(?:ban nha|can nha|nha cap 4|nha rieng|nha pho|nha [1-9] tang)\b")
    group = group.mask(mixed & land & ~house, "Đất nền / Đất thổ cư")
    group = group.mask(mixed & house & ~land, "Nhà riêng / Nhà nguyên căn")
    return group


def clean_source(raw, source):
    """Điều chỉnh định dạng nguồn rồi dùng bộ làm sạch chung."""
    if source != "NhaDat24h":
        return clean_dataframe(raw, source)

    adapted = raw.copy()
    floor_text = raw.floors.map(normalize_text)
    source_floors = floor_text.str.extract(r"^\s*(\d+)\s*\(\s*tang\s*\)\s*$", expand=False)
    adapted["floors"] = raw.floors.mask(source_floors.notna(), source_floors + " tầng")
    data = clean_dataframe(adapted, source)
    data["property_type_group"] = map_source_property_type(
        data, data.title.map(normalize_text)
    )
    return data


def standardize_sources(raw):
    """Chạy cùng quy tắc bổ sung và kiểm tra chất lượng cho các nguồn đã đọc."""
    combined = pd.concat(
        [clean_source(frame, source) for source, frame in raw.items()],
        ignore_index=True,
    )
    combined = standardize_times(apply_numeric_limits(combined))
    before_frame = combined[[column for column in OUTPUT_COLUMNS if column in combined]].copy()
    combined, summary, evidence = merge_description_features(combined)
    url_dup = quality.url_duplicate_mask(combined)
    content_dup = quality.content_duplicate_mask(combined)
    combined["is_duplicate"] = url_dup | content_dup
    combined["is_cross_source_candidate"] = quality.cross_source_candidate_mask(combined)
    for column in combined.select_dtypes(include="object").columns:
        combined[column] = combined[column].astype("string")
    combined.loc[url_dup, "data_issues"] += "; Trùng URL"
    combined.loc[content_dup, "data_issues"] += "; Nghi trùng nội dung"
    combined["data_issues"] = combined.data_issues.map(
        lambda text: "; ".join(dict.fromkeys(p for p in text.split("; ") if p))
    )
    if len(combined) != sum(map(len, raw.values())) or combined.id.duplicated().any():
        raise ValueError("Số dòng hoặc id không khớp dữ liệu raw")
    return combined, before_frame, summary, evidence


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Chuẩn hóa và tổ chức dữ liệu và thời gian tin đăng CafeLand, Guland và Nhà Đất 24h"
    )
    parser.add_argument(
        "--project-root", type=Path, default=BASE_DIR, help="Thư mục gốc chứa data/raw"
    )
    parser.add_argument(
        "--repeats",
        type=int,
        choices=[3, 4, 5],
        default=3,
        help="Số lần đo mỗi định dạng",
    )
    args = parser.parse_args()
    main(base_dir=args.project_root, repeats=args.repeats)

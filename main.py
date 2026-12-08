"""Điểm chạy crawler cho các nguồn bất động sản."""

import argparse

from src.scrapers.guland import listing_guland, detail_guland
from src.scrapers.cafeland import listing_cafeland, detail_cafeland
from src.scrapers.nhadat24h import listing_nhadat24h, detail_nhadat24h
from src.scrapers.common import client

TARGET_COUNT_CAFELAND = 10_000
TARGET_COUNT_GULAND = 10_000
TARGET_COUNT_NHADAT24H = 10_000


def main(*, default_site="all", default_stage="all"):
    parser = argparse.ArgumentParser(
        description="Thu thập tin đăng bất động sản theo nguồn"
    )
    parser.add_argument(
        "--site", choices=["all", "cafeland", "guland", "nhadat24h"],
        default=default_site,
    )
    parser.add_argument(
        "--stage", choices=["all", "listing", "detail"], default=default_stage,
    )
    parser.add_argument(
        "--target", type=int, help="Tổng số tin cần có, gồm cả tin đã lưu",
    )
    parser.add_argument(
        "--retry-errors", action="store_true", help="Thử lại URL đã lỗi đủ ngưỡng",
    )
    parser.add_argument(
        "--restart-listing", action="store_true",
        help="Duyệt lại listing từ đầu, giữ CSV",
    )
    args = parser.parse_args()
    if args.target is not None and args.target <= 0:
        parser.error("--target phải lớn hơn 0")

    client.reset_policy()

    sources = [
        ("cafeland", listing_cafeland, detail_cafeland, TARGET_COUNT_CAFELAND),
        ("guland", listing_guland, detail_guland, TARGET_COUNT_GULAND),
        ("nhadat24h", listing_nhadat24h, detail_nhadat24h, TARGET_COUNT_NHADAT24H),
    ]
    sources = [item for item in sources if args.site in ("all", item[0])]

    incomplete = False
    # Chạy hết listing trước khi chuyển sang detail. Các bước độc lập vẫn tiếp tục
    # sau khi một nguồn báo lỗi, để tận dụng danh sách URL đã lưu.
    if args.stage in ("all", "listing"):
        for _, listing, _, target in sources:
            target = args.target or target
            summary = listing.main(target, restart_listing=args.restart_listing)
            incomplete |= summary["stop_reason"] not in (None, "end_of_pages")
            if args.stage == "listing":
                incomplete |= summary["saved_total"] < target

    if args.stage in ("all", "detail"):
        for _, _, detail, target in sources:
            target = args.target or target
            summary = detail.main(target, retry_errors=args.retry_errors)
            incomplete |= summary["saved_total"] < target or bool(summary["stop_reason"])

    return int(incomplete)


if __name__ == "__main__":
    raise SystemExit(main())

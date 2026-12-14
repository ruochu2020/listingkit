"""Command line entry point: ``listingkit check`` and ``listingkit pack``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .checks import Report, check_images, check_specs, check_title
from .pack import PLATFORMS, load_product, write_packs

REQUIRED_SPECS = ["材质", "尺寸", "供电方式"]


def _resolve(base: Path, names: list[str]) -> list[Path]:
    return [base / n for n in names]


def cmd_check(args: argparse.Namespace) -> int:
    product_path = Path(args.product)
    product = load_product(product_path)
    base = product_path.parent

    combined = Report()
    for platform in PLATFORMS:
        title = product.get("titles", {}).get(platform) or product["name"]
        for f in check_title(title, platform).findings:
            combined.add(f.level, f.code, f"[{platform}] {f.message}")

    main = _resolve(base, product.get("main_images", []))
    detail = _resolve(base, product.get("detail_images", []))
    if product.get("white_bg"):
        main = main + [base / product["white_bg"]]
    for f in check_images(main, detail).findings:
        combined.add(f.level, f.code, f.message)

    for f in check_specs(product.get("specs", {}), REQUIRED_SPECS).findings:
        combined.add(f.level, f.code, f.message)

    print(combined.render())
    return 0 if combined.ok else 1


def cmd_pack(args: argparse.Namespace) -> int:
    product = load_product(args.product)
    written = write_packs(product, args.out)
    for path in written:
        print(path)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="listingkit",
        description="Check and generate multi-platform product listings "
                    "for small merchants (Pinduoduo / Taobao / Douyin / mall).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="validate titles, images and specs")
    p_check.add_argument("product", help="path to product.json")
    p_check.set_defaults(func=cmd_check)

    p_pack = sub.add_parser("pack", help="write per-platform listing drafts")
    p_pack.add_argument("product", help="path to product.json")
    p_pack.add_argument("--out", default="packs", help="output directory")
    p_pack.set_defaults(func=cmd_pack)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

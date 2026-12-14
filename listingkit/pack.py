"""Generate per-platform listing drafts from one product record.

A merchant selling the same item on Pinduoduo, Taobao, Douyin and a
self-built mall writes the same facts four times, in four shapes. This
module renders those drafts from a single ``product.json`` so the facts
(price, stock, specs, image order) cannot drift between platforms.
"""

from __future__ import annotations

import json
from pathlib import Path

PLATFORMS = ("pinduoduo", "taobao", "douyin", "mall")


def load_product(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _spec_lines(product: dict) -> list[str]:
    return [f"- {k}：{v}" for k, v in product.get("specs", {}).items()]


def _image_lines(label: str, images: list[str]) -> list[str]:
    lines = [f"{label}（按顺序）："]
    lines += [f"  {i}. {name}" for i, name in enumerate(images, 1)]
    return lines


def render_pack(product: dict, platform: str) -> str:
    title = product.get("titles", {}).get(platform) or product["name"]
    price = product["price"]
    stock = product["stock"]
    lines = [f"# {product['name']} — {platform} 上架草稿", ""]

    if platform == "pinduoduo":
        single = round(price + 1, 2)
        lines += [
            f"- 标题：{title}",
            f"- 拼单价：¥{price}（单买价至少高 1 元，设 ¥{single}）",
            f"- 库存：{stock}",
            "- 类目：按实物选末级类目；品牌/资质无依据不填",
            "- 发货运费：店铺默认模板",
        ]
    elif platform == "taobao":
        lines += [
            f"- 标题：{title}",
            f"- 一口价：¥{price}",
            f"- 库存：{stock}",
            "- 类目：按实物选末级类目（摆件类走家居饰品>摆件类>装饰摆件）",
            "- 白底图放白底图位（选填）；主图与详情图分开、同一商品逐张核对",
            "- 运费发货：店铺默认模板",
        ]
    elif platform == "douyin":
        lines += [
            f"- 标题：{title}",
            f"- 售价：¥{price}",
            f"- 库存：{stock}",
            "- 类目：按实物选末级类目；必填属性无事实支持时停下确认，不乱选",
        ]
    else:  # mall
        lines += [
            f"- 标题：{title}",
            f"- 售价：¥{price}",
            f"- 库存：{stock}",
        ]

    lines += ["", "## 参数（只写实物核实过的事实）", *_spec_lines(product), ""]
    lines += _image_lines("主图", product.get("main_images", []))
    if product.get("white_bg"):
        lines.append(f"白底图：{product['white_bg']}")
    lines += _image_lines("详情图", product.get("detail_images", []))
    return "\n".join(lines) + "\n"


def write_packs(product: dict, out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for platform in PLATFORMS:
        path = out / f"{platform}.md"
        path.write_text(render_pack(product, platform), encoding="utf-8")
        written.append(path)
    return written

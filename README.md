# listingkit

Multi-platform product listing checks and draft packs for small merchants who sell the same item on Pinduoduo, Taobao, Douyin and a self-built mall.

跨平台商品上架检查与草稿生成工具，面向同时在拼多多、淘宝、抖店和自建商城卖货的小商家。

## Why

Listing one product on four platforms means re-checking the same facts four times. The failures are mundane and expensive:

- a title carrying an absolute or efficacy claim that a platform rejects,
- main images and detail images accidentally coming from **different products** (or different colourways) because the wrong folder was uploaded,
- duplicate images across the main and detail sets,
- undersized main images that platforms compress into mush,
- price/stock/specs drifting between platforms because each draft was typed by hand.

`listingkit` keeps one `product.json` as the source of truth, validates it, and renders a per-platform listing draft from it.

## Install

```bash
pip install git+https://github.com/ruochu2020/listingkit.git
# or, from a checkout: pip install -e .
```

Requires Python 3.10+ and Pillow.

## Usage

Describe the product once:

```json
{
  "name": "藏式八吉祥供灯",
  "price": 169,
  "stock": 50,
  "specs": {
    "材质": "高透工艺树脂 + 仿古鎏金底座",
    "尺寸": "高约35厘米 / 底座直径约13厘米",
    "供电方式": "充电 / 插电两用（底部独立开关）"
  },
  "titles": {
    "pinduoduo": "八吉祥藏式供灯充电插电双用35cm大号佛堂供奉长明灯摆件",
    "taobao": "藏式八吉祥佛前供灯充电插电两用长明灯35cm佛堂家用供奉摆件"
  },
  "main_images": ["主图1.jpg", "主图2.jpg", "主图3.jpg", "主图4.jpg", "主图5.jpg"],
  "white_bg": "白底图.jpg",
  "detail_images": ["详情1.jpg", "详情2.jpg", "详情3.jpg", "详情4.jpg", "详情5.jpg", "详情6.jpg"]
}
```

Validate titles, images and specs:

```bash
listingkit check product.json
```

```
OK: no findings
```

Generate per-platform drafts (`pinduoduo.md`, `taobao.md`, `douyin.md`, `mall.md`):

```bash
listingkit pack product.json --out packs
```

The Pinduoduo draft applies the platform rule that the single-buy price must be at least ¥1 above the group price; the Taobao draft reminds you to keep main and detail image sets separate and verified as the same product.

A worked example record lives in `examples/bajixiang-gongdeng/product.json` (a Tibetan-style offering lamp listed on all four platforms). The example ships the JSON only — point its image paths at your own product photos before running `check`, or it will (correctly) report the images as missing.

## What `check` validates

- **Titles** — per-platform length limits and a floor list of restricted absolute/efficacy words.
- **Images** — existence and readability, main-image size and 1:1 aspect guidance, white-background presence, byte-identical duplicates, and perceptual-hash near-duplicates *across* the main and detail sets (the mixed-folder mistake).
- **Specs** — required fields present (material, size, power by default).

## Development

```bash
python -m unittest discover -s tests -v
```

## License

MIT

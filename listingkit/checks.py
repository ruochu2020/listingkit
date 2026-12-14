"""Listing quality checks: titles, images, and cross-set consistency.

Born from real merchant pain: listing the same product on Pinduoduo, Taobao,
Douyin and a self-built mall means re-checking titles, image sets and specs
four times. The most common failures are mundane:

* titles carrying absolute/efficacy claims that platforms reject,
* main images and detail images accidentally coming from *different*
  products (or different colourways) of the same line,
* undersized or wrongly-proportioned images that platforms compress badly.

These checks catch those before submission.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

# Absolute / efficacy claims that Chinese e-commerce platforms routinely
# reject under advertising-law keyword screening. Merchants extend this
# list per category; it is a floor, not a ceiling.
BANNED_WORDS = [
    "最", "第一", "唯一", "顶级", "极致", "国家级", "世界级", "首选",
    "销量第一", "100%", "永久", "万能", "包治", "根治", "特效",
    "神效", "祖传秘方", "包退", "保过", "无敌", "绝无仅有",
    "史无前例", "前无古人", "最高", "最低", "最佳", "最大", "最小",
]

# Platform title length limits (characters). Values are the publish-page
# limits merchants hit in practice; keep titles well under them.
TITLE_LIMITS = {
    "pinduoduo": 60,
    "taobao": 60,
    "douyin": 60,
    "mall": 80,
}


@dataclass
class Finding:
    level: str  # "error" | "warn"
    code: str
    message: str


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)

    def add(self, level: str, code: str, message: str) -> None:
        self.findings.append(Finding(level, code, message))

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "error"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def render(self) -> str:
        if not self.findings:
            return "OK: no findings"
        lines = []
        for f in self.findings:
            mark = "ERROR" if f.level == "error" else "WARN "
            lines.append(f"[{mark}] {f.code}: {f.message}")
        return "\n".join(lines)


def check_title(title: str, platform: str, banned: list[str] | None = None) -> Report:
    report = Report()
    limit = TITLE_LIMITS.get(platform)
    if limit is not None and len(title) > limit:
        report.add("error", "title-too-long",
                   f"title is {len(title)} chars, {platform} limit is {limit}")
    for word in (banned if banned is not None else BANNED_WORDS):
        if word in title:
            report.add("error", "banned-word",
                       f"title contains restricted word: {word}")
    if not title.strip():
        report.add("error", "title-empty", "title is empty")
    return report


def _average_hash(img: Image.Image, size: int = 8) -> int:
    gray = img.convert("L").resize((size, size), Image.LANCZOS)
    pixels = list(gray.getdata())
    avg = sum(pixels) / len(pixels)
    bits = 0
    for p in pixels:
        bits = (bits << 1) | (1 if p > avg else 0)
    return bits


def _hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


@dataclass
class ImageInfo:
    path: Path
    width: int
    height: int
    ahash: int
    sha256: str
    white_bg: bool


def inspect_image(path: str | Path) -> ImageInfo:
    p = Path(path)
    data = p.read_bytes()
    with Image.open(p) as img:
        img.load()
        w, h = img.size
        ahash = _average_hash(img)
        rgb = img.convert("RGB")
        corners = [rgb.getpixel((2, 2)), rgb.getpixel((w - 3, 2)),
                   rgb.getpixel((2, h - 3)), rgb.getpixel((w - 3, h - 3))]
        white_bg = all(all(c >= 245 for c in px) for px in corners)
    return ImageInfo(p, w, h, ahash, hashlib.sha256(data).hexdigest(), white_bg)


def check_images(main: list[str | Path], detail: list[str | Path],
                 min_main_px: int = 800) -> Report:
    """Check main/detail image sets, including cross-set duplication.

    The cross-set check exists because mixing one product's detail images
    into another product's listing is a real, listing-killing mistake:
    identical or near-identical images appearing in *both* the main set
    and the detail set usually mean the wrong folder was uploaded.
    """
    report = Report()
    main_infos: list[ImageInfo] = []
    detail_infos: list[ImageInfo] = []

    for label, paths, sink in (("main", main, main_infos),
                               ("detail", detail, detail_infos)):
        if not paths:
            report.add("error", f"{label}-empty", f"no {label} images given")
        for path in paths:
            p = Path(path)
            if not p.exists():
                report.add("error", "image-missing", f"{label} image not found: {p}")
                continue
            try:
                sink.append(inspect_image(p))
            except Exception as exc:  # unreadable/corrupt image
                report.add("error", "image-unreadable", f"{p}: {exc}")

    for info in main_infos:
        if min(info.width, info.height) < min_main_px:
            report.add("warn", "main-too-small",
                       f"{info.path.name} is {info.width}x{info.height}, "
                       f"main images should be at least {min_main_px}px")
        ratio = info.width / info.height
        if abs(ratio - 1.0) > 0.05:
            report.add("warn", "main-not-square",
                       f"{info.path.name} aspect {ratio:.2f}, "
                       "marketplace main images display best at 1:1")

    seen: dict[str, str] = {}
    for info in main_infos + detail_infos:
        if info.sha256 in seen:
            report.add("error", "duplicate-image",
                       f"{info.path.name} is byte-identical to {seen[info.sha256]}")
        seen[info.sha256] = info.path.name

    for m in main_infos:
        for d in detail_infos:
            if m.sha256 != d.sha256 and _hamming(m.ahash, d.ahash) <= 4:
                report.add("warn", "cross-set-similar",
                           f"main {m.path.name} and detail {d.path.name} look "
                           "near-identical; confirm both belong to this product "
                           "and the sets were not mixed up")

    if main_infos and not any(i.white_bg for i in main_infos):
        report.add("warn", "no-white-bg",
                   "no white-background image in the main set; several "
                   "platforms use it for search/feed placement")
    return report


def check_specs(specs: dict, required: list[str]) -> Report:
    report = Report()
    for key in required:
        value = specs.get(key)
        if value is None or (isinstance(value, str) and not value.strip()):
            report.add("error", "spec-missing", f"required spec missing: {key}")
    return report

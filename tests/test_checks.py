import tempfile
import unittest
from pathlib import Path

from PIL import Image

from listingkit.checks import check_images, check_specs, check_title
from listingkit.pack import render_pack


def _img(path: Path, size=(1000, 1000), color=(200, 180, 160)):
    Image.new("RGB", size, color).save(path)


class TitleTests(unittest.TestCase):
    def test_banned_word_caught(self):
        report = check_title("全网第一供灯", "taobao")
        self.assertFalse(report.ok)

    def test_clean_title_passes(self):
        report = check_title("藏式八吉祥供灯充电插电两用35cm佛堂摆件", "pinduoduo")
        self.assertTrue(report.ok)

    def test_too_long_caught(self):
        report = check_title("灯" * 61, "taobao")
        self.assertFalse(report.ok)


class ImageTests(unittest.TestCase):
    def test_duplicate_across_sets_caught(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            _img(base / "main1.jpg")
            _img(base / "detail1.jpg")  # identical content
            report = check_images([base / "main1.jpg"], [base / "detail1.jpg"])
            codes = [f.code for f in report.findings]
            self.assertIn("duplicate-image", codes)

    def test_distinct_sets_pass(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            _img(base / "main1.jpg", color=(255, 255, 255))
            _img(base / "detail1.jpg", color=(30, 30, 30))
            report = check_images([base / "main1.jpg"], [base / "detail1.jpg"])
            self.assertTrue(report.ok)

    def test_missing_image_caught(self):
        report = check_images(["nope.jpg"], ["also-nope.jpg"])
        self.assertFalse(report.ok)


class SpecTests(unittest.TestCase):
    def test_missing_spec_caught(self):
        report = check_specs({"材质": "树脂"}, ["材质", "尺寸"])
        self.assertFalse(report.ok)


class PackTests(unittest.TestCase):
    def test_pinduoduo_single_price_rule(self):
        product = {
            "name": "测试供灯", "price": 169, "stock": 50,
            "specs": {"材质": "树脂"}, "titles": {},
            "main_images": ["m1.jpg"], "detail_images": ["d1.jpg"],
        }
        text = render_pack(product, "pinduoduo")
        self.assertIn("¥170", text)


if __name__ == "__main__":
    unittest.main()

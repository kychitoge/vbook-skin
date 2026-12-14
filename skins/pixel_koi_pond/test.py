"""Automated validation and acceptance tests for the ``pixel_koi_pond`` skin.

Usage:
    python -m unittest skins/pixel_koi_pond/test.py -v
"""
import hashlib
import json
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SKIN_DIR = Path(__file__).resolve().parent
ROOT = SKIN_DIR.parent.parent
SKIN_JSON = SKIN_DIR / "skin.json"
ZIP_PATH = ROOT / "dist" / "pixel_koi_pond.zip"
CATALOG_PATH = ROOT / "catalog.json"

REQUIRED_BASES = {"Flat", "Material3", "LiquidGlass"}
REQUIRED_COMPONENTS = [
    "surface.card", "surface.inset", "surface.dialog", "surface.dialog:title",
    "surface.sheet", "surface.sheet:handle", "surface.menu", "surface.field",
    "bar.top", "bar.top:title", "bar.bottom", "bar.bottom:center",
    "bar.player", "bar.rail",
    "control", "control.button", "control.button.primary", "control.button.filled",
    "control.iconButton", "control.iconButton.wide", "control.iconButton.plain",
    "control.chip", "control.tile", "control.row", "control.row:title",
    "control.iconWell", "control.fab", "control.segment", "control.menuItem",
    "control.scrollbar", "control.refresh",
    "indicator", "indicator.tab", "indicator.nav", "indicator.segment",
    "toggle.switch:track", "toggle.switch:thumb", "toggle.checkbox", "toggle.radio",
    "value.progress", "value.progress:segment",
    "value.slider:track", "value.slider:thumb",
    "value.circular", "value.loading", "value.streak",
    "media.cover", "media.cover:tag", "media.avatar", "media.greeting",
    "media.illustration", "media.illustration:title",
    "separator.divider", "separator.section",
    "feedback.badge", "feedback.tag", "feedback.placeholder", "feedback.snackbar",
]

CONTRAST_PAIRS = [
    ("text", "background"),
    ("text", "paper"),
    ("accent", "paper"),
    ("onSurface", "surface"),
    ("onSurfaceVariant", "surface"),
    ("onPrimary", "primary"),
    ("onPrimaryContainer", "primaryContainer"),
    ("onSecondary", "secondary"),
    ("onSecondaryContainer", "secondaryContainer"),
    ("ribbonInk", "ribbon"),
    ("onError", "error"),
    ("primary", "surface"),
]


def hex_to_rgb(c):
    if not isinstance(c, str) or not c.startswith("#"):
        return None
    c = c[1:]
    if len(c) in (6, 8):
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return None


def rel_lum(rgb):
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast_ratio(c1, c2):
    l1, l2 = rel_lum(c1), rel_lum(c2)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def resolve_token(name, tokens):
    seen = set()
    val = tokens.get(name, name)
    while isinstance(val, str) and not val.startswith("#") and "@" not in val and val in tokens and val not in seen:
        seen.add(val)
        val = tokens[val]
    return hex_to_rgb(val) if isinstance(val, str) else None


def iter_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from iter_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from iter_strings(v)


def time_to_minutes(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


class TestPixelKoiPondV4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SKIN_JSON.is_file():
            cls.skin = None
            cls.raw = ""
        else:
            cls.raw = SKIN_JSON.read_text("utf-8")
            cls.skin = json.loads(cls.raw)

    def _require_skin(self):
        self.assertIsNotNone(self.skin, f"Missing {SKIN_JSON}")

    def test_ac01_three_bases(self):
        self._require_skin()
        app = self.skin.get("app", {})
        all_bases = {app.get("base")} | set(app.get("bases", []))
        self.assertEqual(all_bases, REQUIRED_BASES, f"Expected bases {REQUIRED_BASES}, got {all_bases}")

    def test_ac02_full_component_coverage(self):
        self._require_skin()
        comps = self.skin.get("app", {}).get("components", {})
        missing = [c for c in REQUIRED_COMPONENTS if c not in comps]
        self.assertEqual(missing, [], f"Missing app.components entries: {missing}")

    def test_ac02_unified_typography_and_global(self):
        self._require_skin()
        app = self.skin.get("app", {})
        t = app.get("type", {})
        self.assertEqual(set(t.keys()), {"display", "title", "heading", "body", "label", "caption"})
        for role in ("display", "title", "heading", "body", "label", "caption"):
            self.assertEqual(t[role].get("font"), "sans", f"{role} should use unified sans font")
        g = app.get("global", {})
        for k in ("motion", "transition", "press", "haptic", "ripple", "iconStyle"):
            self.assertIn(k, g)
        # Streak segments configured
        self.assertIn("value.streak:segment", app.get("components", {}))

    def test_ac02_metadata(self):
        self._require_skin()
        self.assertEqual(self.skin.get("schema"), 1)
        self.assertEqual(self.skin.get("minApp"), 3)
        self.assertEqual(self.skin.get("id"), "pixel_koi_pond")
        self.assertGreaterEqual(self.skin.get("version", 0), 4)
        self.assertEqual(self.skin.get("author"), "kychitoge")
        self.assertIn("en", self.skin.get("name", {}))
        self.assertIn("vi", self.skin.get("name", {}))
        self.assertIn("en", self.skin.get("description", {}))
        self.assertIn("vi", self.skin.get("description", {}))

    def test_ac03_no_duplicate_images(self):
        self._require_skin()
        img_dir = SKIN_DIR / "images"
        self.assertTrue(img_dir.is_dir())
        files = sorted(p for p in img_dir.iterdir() if p.is_file())
        self.assertGreaterEqual(len(files), 16, "Expected procedural image assets + koi swim imageSets")
        hashes = {}
        for p in files:
            h = hashlib.md5(p.read_bytes()).hexdigest()
            hashes.setdefault(h, []).append(p.name)
        dups = {h: v for h, v in hashes.items() if len(v) > 1}
        self.assertEqual(dups, {}, f"Duplicate image bytes found: {dups}")

    def test_ac04_reader_imagesets_and_spine(self):
        self._require_skin()
        reader = self.skin.get("reader", {})
        self.assertIn("body", reader)
        self.assertGreaterEqual(len(reader.get("layers", [])), 8)
        image_sets = self.skin.get("imageSets", {})
        self.assertIn("koiLight", image_sets)
        self.assertIn("koiDark", image_sets)
        for sname, cfg in image_sets.items():
            pat = cfg["pattern"]
            count = cfg["count"]
            for i in range(1, count + 1):
                rel = pat.replace("{i:2}", f"{i:02d}").replace("{i}", str(i))
                self.assertTrue((SKIN_DIR / rel).is_file(), f"Missing imageSet {sname} frame: {rel}")
        spine = self.skin.get("spine", {})
        self.assertIn(spine.get("style"), {"shade", "line", "stitch", "none"})
        has_spine_layer = any(l.get("anchor") == "spine" for l in reader.get("layers", []))
        self.assertTrue(has_spine_layer, "Expected at least one reader layer anchored to spine")
        # Borderless reader & no phase clutter
        has_body_border = any(
            l.get("type") == "shape" and l.get("anchor") == "body" and l.get("stroke")
            for l in reader.get("layers", [])
        )
        self.assertFalse(has_body_border, "Reader body should be borderless (no frame stroke)")
        has_phase_text = any(
            l.get("type") == "text" and "phase" in str(l.get("value", ""))
            for l in reader.get("layers", [])
        )
        self.assertFalse(has_phase_text, "Reader should not display day/night phase clutter")

    def test_ac05_wcag_aa_contrast(self):
        self._require_skin()
        base = dict(self.skin.get("tokens", {}))
        checks = [("base", base)]
        for st in self.skin.get("timeline", []):
            m = dict(base)
            m.update(st.get("tokens", {}))
            checks.append((f"timeline {st['at']}", m))
        for pal in self.skin.get("palettes", []):
            m = dict(base)
            m.update(pal.get("tokens", {}))
            checks.append((f"palette {pal.get('when')}", m))

        failures = []
        for label, toks in checks:
            for fg, bg in CONTRAST_PAIRS:
                c1, c2 = resolve_token(fg, toks), resolve_token(bg, toks)
                self.assertIsNotNone(c1, f"Unresolved token {fg} in {label}")
                self.assertIsNotNone(c2, f"Unresolved token {bg} in {label}")
                cr = contrast_ratio(c1, c2)
                if cr < 4.5:
                    failures.append(f"{label}: {fg}/{bg} = {cr:.2f}:1")
        self.assertEqual(failures, [], "WCAG AA contrast failures:\n" + "\n".join(failures))

    def test_ac06_timeline_and_no_noop_gradient(self):
        self._require_skin()
        tl = self.skin.get("timeline", [])
        by_time = {st["at"]: st for st in tl}
        self.assertIn("05:15", by_time)
        self.assertIn("05:30", by_time)
        self.assertIn("19:45", by_time)
        self.assertIn("20:00", by_time)
        self.assertLessEqual(time_to_minutes("05:30") - time_to_minutes("05:15"), 15)
        self.assertLessEqual(time_to_minutes("20:00") - time_to_minutes("19:45"), 15)
        for s in iter_strings(self.skin):
            m = re.match(r"linear-gradient\([^,]+,\s*([^,\s)]+),\s*([^,\s)]+)\)", s)
            if m:
                self.assertNotEqual(m.group(1), m.group(2), f"No-op gradient found: {s}")

    def test_ac07_security_refs_icons_license(self):
        self._require_skin()
        # No path traversal in asset paths
        for key in ("preview", "appPreview"):
            val = self.skin.get(key, "")
            self.assertTrue(val and not val.startswith("/") and ".." not in val)
            self.assertTrue((SKIN_DIR / val).is_file(), f"Missing {key}: {val}")
        for ref in re.findall(r"images/[A-Za-z0-9_.\-{}:]+", self.raw):
            self.assertNotIn("..", ref)
            if "{" not in ref:
                self.assertTrue((SKIN_DIR / ref).is_file(), f"Broken image ref: {ref}")
        # Icons XML & LICENSE-LUCIDE.txt
        self.assertTrue((SKIN_DIR / "LICENSE-LUCIDE.txt").is_file())
        icon_files = sorted((SKIN_DIR / "icons").glob("*.xml"))
        self.assertGreaterEqual(len(icon_files), 15)
        for ic in icon_files:
            raw_xml = ic.read_text("utf-8")
            self.assertLessEqual(raw_xml.count("h2v2h-2z"), 3, f"Blocky pixel-mosaic icon found: {ic.name}")
            root = ET.fromstring(raw_xml.encode("utf-8"))
            self.assertEqual(root.tag, "vector", f"{ic.name} root tag is {root.tag}")
        # Prevent indicator.nav unselected tint regression (white-on-light / black-on-dark)
        ind = self.skin["app"]["components"]["indicator"]
        self.assertNotEqual(ind.get("content"), "onPrimary", "Base indicator must not leak onPrimary to unselected nav icons")
        self.assertEqual(self.skin["app"]["components"]["indicator.nav"].get("content"), "onSurfaceVariant")

    def test_ac08_deterministic_build(self):
        self._require_skin()
        subprocess.run([sys.executable, str(ROOT / "build.py")], check=True, cwd=ROOT)
        self.assertTrue(ZIP_PATH.is_file())
        h1 = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
        size = ZIP_PATH.stat().st_size
        self.assertLessEqual(size, 8 * 1024 * 1024, f"Zip too large: {size} bytes")
        subprocess.run([sys.executable, str(ROOT / "build.py")], check=True, cwd=ROOT)
        h2 = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
        self.assertEqual(h1, h2, "build.py output is not deterministic")
        catalog = json.loads(CATALOG_PATH.read_text("utf-8"))
        entries = [s for s in catalog["skins"] if s["id"] == "pixel_koi_pond"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["scopes"], ["reader", "app"])
        self.assertTrue(entries[0]["url"].startswith("https://raw.githubusercontent.com/kychitoge/vbook-skin/main/"))
        with zipfile.ZipFile(ZIP_PATH) as zf:
            names = set(zf.namelist())
            self.assertIn("skin.json", names)
            self.assertIn("LICENSE-LUCIDE.txt", names)
            for dev_file in ("generate.py", "test.py", "spec.md"):
                self.assertNotIn(dev_file, names, f"Dev-only file leaked into archive: {dev_file}")


if __name__ == "__main__":
    unittest.main()

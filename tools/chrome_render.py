"""Cross-platform SVG rasterization helper using headless Chrome or Edge.

Requires ImageMagick (``magick``) when converting the temporary PNG screenshot
to a stripped PNG or JPEG target. Set the ``CHROME`` environment variable to
override browser auto-detection.
"""
import os, pathlib, re, shutil, subprocess

def _find_chrome() -> str:
    env = os.environ.get("CHROME")
    if env and pathlib.Path(env).is_file():
        return env
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if pathlib.Path(path).is_file():
            return path
    for cmd in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(cmd)
        if found:
            return found
    raise FileNotFoundError("Chrome/Edge not found. Set the CHROME environment variable to the browser executable.")

CHROME = _find_chrome()

def chrome_render(svg_text: str, target: pathlib.Path):
    """Rasterises an SVG with Chrome headless (ImageMagick's own renderer drops unfilled strokes)."""
    w = int(float(re.search(r'width="([\d.]+)"', svg_text).group(1)))
    h = int(float(re.search(r'height="([\d.]+)"', svg_text).group(1)))
    target.parent.mkdir(parents=True, exist_ok=True)
    html = target.with_suffix(".tmp.html")
    html.write_text(f'<!doctype html><html><body style="margin:0;background:transparent">{svg_text}</body></html>')
    png = target.with_suffix(".tmp.png")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--default-background-color=00000000", f"--window-size={w},{h}", f"--screenshot={png}", html.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    html.unlink()
    if target.suffix == ".png":
        subprocess.run(["magick", str(png), "-strip", str(target)], check=True)
    else:
        subprocess.run(["magick", str(png), "-quality", "86", str(target)], check=True)
    png.unlink()

"""Saves two real pages of a product as preview pictures for its pins.
Usage: python tools/page_pictures.py <key> <file.pdf> <front page> <back page>   (needs pdftoppm)
Pick pages that look full and useful: a filled table, checklist or plan. Not the cover and not a blank page."""
import subprocess, sys, tempfile, pathlib
from PIL import Image

key, pdf, *pages = sys.argv[1:]
out = pathlib.Path(__file__).resolve().parent.parent / "assets/pages"
out.mkdir(exist_ok=True)
for n, page in enumerate(pages[:2], 1):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-r", "150", "-png", "-singlefile", "-f", page, "-l", page, pdf, t + "/p"], check=True)
        im = Image.open(t + "/p.png").convert("RGB")
        im.thumbnail((900 if im.width > im.height else 640, 900), Image.LANCZOS)
        im.save(out / f"{key}-{n}.jpg", quality=85)

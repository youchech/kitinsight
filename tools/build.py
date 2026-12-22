"""Builds the site into _site/: one page and image per pin whose date has come, plus one RSS feed per board.
Usage: python tools/build.py [--today YYYY-MM-DD]"""
import json, sys, html, datetime, pathlib, shutil, email.utils
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
W, H, M = 1000, 1500, 76
load = lambda n: json.loads((ROOT / n).read_text(encoding="utf-8"))
font = lambda w, s: ImageFont.truetype(str(ROOT / f"fonts/Inter-{w}.otf"), s)
esc = lambda s: html.escape(s, quote=True)


def wrap(d, text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and d.textlength(t, font=f) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


def draw_pin(pin, prod, path):
    im = Image.new("RGB", (W, H), prod["color"])
    d = ImageDraw.Draw(im)
    bf = font("SemiBold", 34)
    d.text((M, 84), pin["badge"], font=bf, fill=prod["accent"])
    for size in range(88, 55, -4):
        tf = font("Bold", size)
        tl = wrap(d, pin["title"], tf, W - 2 * M)
        if len(tl) <= 3:
            break
    y = 150
    for l in tl:
        d.text((M, y), l, font=tf, fill="white")
        y += int(size * 1.16)
    top, bottom = y + 40, H - 210
    for size in range(48, 25, -2):
        pf = font("Medium", size)
        rows = [wrap(d, p, pf, W - 2 * M - 40) for p in pin["points"]]
        lh = int(size * 1.28)
        used = sum(len(r) for r in rows) * lh
        if used + 24 * len(rows) <= bottom - top:
            break
    gap = min(60, (bottom - top - used) // max(1, len(rows)))
    y = top
    for r in rows:
        d.rectangle((M, y + 6, M + 7, y + len(r) * lh - 8), fill=prod["accent"])
        for l in r:
            d.text((M + 40, y), l, font=pf, fill="white")
            y += lh
        y += gap
    d.rectangle((0, H - 160, W, H), fill="white")
    nf = font("Bold", 40)
    while d.textlength(prod["name"], font=nf) > W - 2 * M:
        nf = font("Bold", nf.size - 2)
    d.text((M, H - 128), prod["name"], font=nf, fill=prod["color"])
    d.text((M, H - 74), "kitinsight.gumroad.com", font=font("Medium", 32), fill="#333333")
    im.save(path, quality=88)


CSS = """body{margin:0;font:18px/1.6 system-ui,sans-serif;color:#1d1d1f;background:#fff}
main{max-width:680px;margin:0 auto;padding:32px 20px 64px}header a{font-weight:700;color:inherit;text-decoration:none}
h1{font-size:clamp(30px,6vw,42px);line-height:1.15;margin:28px 0 16px;text-wrap:balance}h2{font-size:24px;margin:44px 0 12px}
li{margin:8px 0}a{color:#4527b8}.buy{display:block;border:1px solid #d5d5da;border-radius:12px;padding:20px;margin:36px 0}
.buy img{width:140px;border-radius:8px;float:right;margin:0 0 8px 16px}.btn{display:inline-block;background:#1d1d1f;color:#fff;
text-decoration:none;font-weight:600;padding:13px 22px;border-radius:8px;margin-top:8px}.pin{width:100%;max-width:420px;height:auto;border-radius:12px}
footer{margin-top:48px;color:#5c5c63;font-size:16px}"""


def page(cfg, title, desc, url, body, image=None):
    v = cfg["pinterest_verify"]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
{f'<meta name="p:domain_verify" content="{esc(v)}">' if v else ''}
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">
{f'<meta property="og:image" content="{image}">' if image else ''}<style>{CSS}</style></head>
<body><main><header><a href="{cfg['site']}/">KitInsight</a></header>
{body}
<footer>KitInsight makes simple planners and templates. <a href="https://kitinsight.gumroad.com">See the full shop</a>.</footer></main></body></html>"""


def buy(cfg, key, p):
    img = f'<img src="{cfg["site"]}/assets/{key}.jpg" alt="{esc(p["name"])}" width="140" height="140">' if (ROOT / f"assets/{key}.jpg").exists() else ""
    return f'<section class="buy">{img}<strong>{esc(p["name"])}</strong><p>{esc(p["line"])}</p><a class="btn" href="{p["url"]}">See it on Gumroad</a></section>'


def main():
    today = sys.argv[sys.argv.index("--today") + 1] if "--today" in sys.argv else str(datetime.datetime.now(datetime.timezone.utc).date())
    cfg, products, allpins = load("config.json"), load("products.json"), load("pins.json")
    slugs = [p["slug"] for p in allpins]
    assert len(slugs) == len(set(slugs)), "duplicate slug in pins.json"
    for p in allpins:
        assert products[p["product"]]["board"] in cfg["boards"], p["slug"]
    pins = [p for p in allpins if p["date"] <= today]
    shutil.rmtree(OUT, ignore_errors=True)
    for s in ("tips", "img", "feeds"):
        (OUT / s).mkdir(parents=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")
    site, items = cfg["site"], {b: [] for b in cfg["boards"]}
    for n, p in enumerate(pins):
        prod = products[p["product"]]
        jpg = OUT / f"img/{p['slug']}.jpg"
        draw_pin(p, prod, jpg)
        url, img = f"{site}/tips/{p['slug']}.html", f"{site}/img/{p['slug']}.jpg"
        lis = "".join(f"<li>{esc(x)}</li>" for x in p["points"])
        body = f"""<h1>{esc(p['title'])}</h1><p>{esc(p['intro'])}</p><ul>{lis}</ul>{buy(cfg, p['product'], prod)}
<img class="pin" src="{img}" alt="{esc(p['title'])}" width="1000" height="1500" loading="lazy">"""
        (OUT / f"tips/{p['slug']}.html").write_text(page(cfg, p["title"], p["intro"], url, body, img), encoding="utf-8")
        desc = f"{p['intro']} {prod['line']} {prod['tags']}"
        assert len(desc) <= 500 and len(p["title"]) <= 100, p["slug"]
        when = datetime.datetime.fromisoformat(p["date"]).replace(hour=6, minute=n % 60, tzinfo=datetime.timezone.utc)
        items[prod["board"]].append(f"""<item><title>{esc(p['title'])}</title><link>{url}</link><guid isPermaLink="true">{url}</guid>
<pubDate>{email.utils.format_datetime(when)}</pubDate><description>{esc(desc)}</description>
<enclosure url="{img}" type="image/jpeg" length="{jpg.stat().st_size}"/></item>""")
    for b, name in cfg["boards"].items():
        (OUT / f"feeds/{b}.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>KitInsight: {esc(name)}</title><link>{site}/</link>
<description>{esc(name)} from KitInsight</description><language>en</language>
{chr(10).join(reversed(items[b][-40:]))}
</channel></rss>""", encoding="utf-8")
    tips = "".join(f'<li><a href="{site}/tips/{p["slug"]}.html">{esc(p["title"])}</a></li>' for p in reversed(pins))
    body = f"<h1>Simple planners, templates and tips</h1><p>Free tips for your money, goals and small business.</p><h2>Latest tips</h2><ul>{tips}</ul><h2>Planners and templates</h2>" + "".join(buy(cfg, k, v) for k, v in products.items())
    (OUT / "index.html").write_text(page(cfg, "KitInsight: planners, templates and free tips", "Free tips for money, goals and small business, plus printable planners and templates.", site + "/", body), encoding="utf-8")
    print(f"{len(pins)} live, {len(allpins) - len(pins)} waiting, last date {max(p['date'] for p in allpins)}")


main()

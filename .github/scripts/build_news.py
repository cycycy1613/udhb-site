"""
Builds a share page for every news post: /news/<slug>/index.html
Each page has its own title, description and thumbnail (Open Graph tags), so links shared on
Facebook, Messenger, X, etc. show the right preview. Run by .github/workflows/news-pages.yml.

Reads only public data (the same data the homepage shows) with the public (publishable) key.
Everything inside news/ is generated: do not edit it by hand.
"""
import html
import json
import re
import shutil
import urllib.request
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path

SITE = "https://urbandecahomesbatangas.com"
SUPABASE_URL = "https://wubcupuuwxuzzxlgwcwl.supabase.co"
PUBLISHABLE_KEY = "sb_publishable_QVObAW3x-pk_xC2-gS9jXw_PsN0wMrP"  # public key, same one the homepage uses
ROOT = Path(__file__).resolve().parents[2]
NEWS = ROOT / "news"
FALLBACK_IMAGE = "https://images.unsplash.com/photo-1560518883-ce09059eeffa?auto=format&fit=crop&w=1600&q=80"
PH = timezone(timedelta(hours=8))
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def get(path):
    req = urllib.request.Request(f"{SUPABASE_URL}/rest/v1/{path}", headers={"apikey": PUBLISHABLE_KEY})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


ALLOWED = {"b", "strong", "i", "em", "u", "s", "br", "p", "div", "span", "ul", "ol", "li", "h1", "h2", "h3", "blockquote", "a"}
VOID = {"br"}
BLOCK = {"p", "div", "li", "h1", "h2", "h3", "blockquote", "br", "ul", "ol"}


class Clean(HTMLParser):
    """Same allow-list as the homepage editor; everything else is dropped (text kept)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.text, self.stack = [], [], []

    def handle_starttag(self, tag, attrs):
        if tag in BLOCK:
            self.text.append("\n")
        if tag not in ALLOWED:
            return
        if tag == "a":
            href = dict(attrs).get("href") or ""
            if re.match(r"^(https?:|mailto:|tel:)", href, re.I):
                self.out.append(f'<a href="{html.escape(href, True)}" target="_blank" rel="noopener noreferrer">')
            else:
                self.out.append("<a>")
        else:
            self.out.append(f"<{tag}>")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in BLOCK:
            self.text.append("\n")
        if tag in ALLOWED and tag not in VOID and tag in self.stack:
            while self.stack:
                t = self.stack.pop()
                self.out.append(f"</{t}>")
                if t == tag:
                    break

    def handle_data(self, data):
        self.out.append(html.escape(data, False))
        self.text.append(data)

    def result(self):
        while self.stack:
            self.out.append(f"</{self.stack.pop()}>")
        plain = re.sub(r"[ \t ]+", " ", "".join(self.text))
        plain = re.sub(r"\s*\n\s*", "\n", plain).strip()
        return "".join(self.out), plain


def clean(caption):
    p = Clean()
    p.feed(caption or "")
    p.close()
    return p.result()


def excerpt(plain, n=200):
    one = re.sub(r"\s+", " ", plain).strip()
    return one if len(one) <= n else one[:n].rstrip() + "…"


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title} | Urban Deca Homes Batangas</title>
<meta name="description" content="{desc}" />
<link rel="canonical" href="{url}" />
<meta property="og:type" content="article" />
<meta property="og:site_name" content="Urban Deca Homes Batangas" />
<meta property="og:locale" content="en_PH" />
<meta property="og:url" content="{url}" />
<meta property="og:title" content="{title}" />
<meta property="og:description" content="{desc}" />
<meta property="og:image" content="{image}" />
<meta property="og:image:alt" content="{title}" />
<meta property="article:published_time" content="{iso}" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{title}" />
<meta name="twitter:description" content="{desc}" />
<meta name="twitter:image" content="{image}" />
<script type="application/ld+json">{ld}</script>
<style>
  *{{box-sizing:border-box}} body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;background:#f1f5f9;color:#334155;line-height:1.65}}
  header{{background:#003366;color:#fff;padding:14px 18px}} header a{{color:#fff;text-decoration:none;font-weight:700;font-size:15px}}
  header span{{color:#f1c40f}} main{{max-width:760px;margin:22px auto;padding:0 14px}}
  article{{background:#fff;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.06)}}
  .hero{{width:100%;height:auto;display:block;background:#0f172a}}
  .content h1,.content h2{{font-size:19px;color:#1e293b;line-height:1.4;margin:14px 0 8px}} .content h3{{font-size:16px;color:#1e293b;margin:12px 0 6px}}
  .body{{padding:22px 22px 26px}} .date{{font-size:12px;color:#94a3b8;font-weight:600}}
  h1{{color:#003366;font-size:clamp(22px,4vw,30px);line-height:1.25;margin:6px 0 14px}}
  .content{{font-size:15px}} .content a{{color:#003366}} .content blockquote{{border-left:3px solid #f1c40f;margin:12px 0;padding:4px 14px;color:#475569}}
  .more{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px;margin-top:18px}} .more img{{width:100%;height:120px;object-fit:cover;border-radius:8px}}
  .cta{{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}}
  .btn{{display:inline-block;padding:11px 18px;border-radius:8px;font-weight:700;font-size:14px;text-decoration:none}}
  .btn-main{{background:#f1c40f;color:#003366}} .btn-alt{{background:#003366;color:#fff}}
  footer{{text-align:center;font-size:12px;color:#94a3b8;padding:20px}}
</style>
</head>
<body>
<header><a href="/">URBAN DECA HOMES <span>BATANGAS</span></a></header>
<main>
<article>
<img class="hero" src="{image}" alt="{title}" />
<div class="body">
<div class="date">{date}</div>
<h1>{title}</h1>
<div class="content">{content}</div>
{gallery}
<div class="cta">
<a class="btn btn-main" href="/#lead-capture">Inquire now</a>
<a class="btn btn-alt" href="/#updates">More updates</a>
</div>
</div>
</article>
</main>
<footer>&copy; Urban Deca Homes Batangas &middot; <a href="/" style="color:#94a3b8">urbandecahomesbatangas.com</a></footer>
</body>
</html>
"""


def build():
    posts = get("blogs?select=id,slug,title,caption,images,timestamp&order=timestamp.desc")
    tmp = ROOT / "news.tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()
    built = []
    for p in posts:
        slug = p.get("slug") or ""
        if not SLUG_RE.match(slug):
            print("skip (bad slug):", p.get("id"))
            continue
        title = (p.get("title") or "Real Estate Update").strip()
        content, plain = clean(p.get("caption"))
        images = [u for u in (p.get("images") or []) if re.match(r"^https?://", u or "")]
        image = images[0] if images else FALLBACK_IMAGE
        when = datetime.fromtimestamp((int(p.get("timestamp") or 0)) / 1000, PH)
        url = f"{SITE}/news/{slug}/"
        ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": title[:110],
              "image": images or [image], "datePublished": when.isoformat(), "mainEntityOfPage": url,
              "publisher": {"@type": "Organization", "name": "Urban Deca Homes Batangas"}}
        gallery = ""
        if len(images) > 1:
            gallery = '<div class="more">' + "".join(
                f'<img src="{html.escape(u, True)}" alt="{html.escape(title, True)}" loading="lazy" />' for u in images[1:]) + "</div>"
        page = PAGE.format(
            title=html.escape(title, True), desc=html.escape(excerpt(plain), True), url=url,
            image=html.escape(image, True), iso=when.isoformat(), date=when.strftime("%B %d, %Y").replace(" 0", " "),
            content=content, gallery=gallery,
            ld=json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"))
        d = tmp / slug
        d.mkdir()
        (d / "index.html").write_text(page, encoding="utf-8")
        built.append((slug, when))
    # /news/ itself just goes to the updates section of the homepage
    (tmp / "index.html").write_text(
        '<!DOCTYPE html><html><head><meta charset="UTF-8"><title>News | Urban Deca Homes Batangas</title>'
        f'<link rel="canonical" href="{SITE}/#updates"><meta http-equiv="refresh" content="0; url=/#updates"></head>'
        '<body><a href="/#updates">Latest updates</a></body></html>', encoding="utf-8")
    if NEWS.exists():
        shutil.rmtree(NEWS)
    tmp.rename(NEWS)
    update_sitemap(built)
    print(f"built {len(built)} news pages")


def update_sitemap(built):
    sm = ROOT / "sitemap.xml"
    text = sm.read_text(encoding="utf-8")
    text = re.sub(r"\s*<!-- news:start -->.*?<!-- news:end -->", "", text, flags=re.S)
    block = "\n  <!-- news:start -->" + "".join(
        f"\n  <url>\n    <loc>{SITE}/news/{s}/</loc>\n    <lastmod>{w.date().isoformat()}</lastmod>\n    <priority>0.6</priority>\n  </url>"
        for s, w in built) + "\n  <!-- news:end -->"
    text = text.replace("\n</urlset>", block + "\n</urlset>")
    sm.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    build()

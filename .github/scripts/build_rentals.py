"""
Builds a page for every approved rental listing: /rentals/<slug>/index.html
Each page has its own title, description and thumbnail (Open Graph tags) for social media.
Run by .github/workflows/news-pages.yml (together with the news pages).

Only folders this script made (they contain GENERATED_MARK) are replaced or removed;
rentals/index.html (the list page) is left alone.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_news import ROOT, SITE, SUPABASE_URL, PUBLISHABLE_KEY, get  # noqa: E402

RENTALS = ROOT / "rentals"
GENERATED_MARK = "<!-- generated-by: build_rentals.py -->"
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CAT = {"staycation": "Staycation", "bed_space": "Bed Space", "unit_for_rent": "Unit for Rent"}
CAT_ICON = {"staycation": "fa-moon", "bed_space": "fa-bed", "unit_for_rent": "fa-building"}
UNIT = {"night": "night", "day": "day", "month": "month", "head_month": "head / month"}
e = lambda v: html.escape(str(v or ""), True)  # noqa: E731


def peso(n):
    n = float(n)
    return "₱" + (f"{n:,.0f}" if n == int(n) else f"{n:,.2f}")


def ph_number(raw):
    d = re.sub(r"\D", "", raw or "")
    if d.startswith("0") and len(d) == 11:
        d = "63" + d[1:]
    elif len(d) == 10 and d.startswith("9"):
        d = "63" + d
    return d


def messenger_link(raw):
    raw = (raw or "").strip()
    m = re.match(r"^(?:https?://)?(?:www\.|m\.|web\.)?(?:facebook\.com|fb\.com|m\.me|messenger\.com/t)/(.+)$", raw, re.I)
    if m:
        rest = m.group(1)
        pid = re.search(r"[?&]id=(\d+)", rest)
        if pid:
            return f"https://m.me/{pid.group(1)}"
        user = re.split(r"[/?#]", rest)[0]
    else:
        user = raw.lstrip("@")
    user = re.sub(r"[^A-Za-z0-9.]", "", user)
    return f"https://m.me/{user}" if user else ""


def contacts_html(r):
    btns = []
    if r.get("phone"):
        n = ph_number(r["phone"])
        btns.append(f'<a class="c c-call" href="tel:+{n}"><i class="fa-solid fa-phone"></i> Call<span class="num">&nbsp;{e(r["phone"])}</span></a>')
        btns.append(f'<a class="c c-sms" href="sms:+{n}"><i class="fa-solid fa-comment-sms"></i> Text</a>')
    if r.get("whatsapp"):
        btns.append(f'<a class="c c-wa" href="https://wa.me/{ph_number(r["whatsapp"])}" target="_blank" rel="noopener"><i class="fa-brands fa-whatsapp"></i> WhatsApp</a>')
    if r.get("messenger"):
        link = messenger_link(r["messenger"])
        if link:
            btns.append(f'<a class="c c-ms" href="{e(link)}" target="_blank" rel="noopener"><i class="fa-brands fa-facebook-messenger"></i> Messenger</a>')
    return "".join(btns)


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
""" + GENERATED_MARK + """
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title} | {cat} | Urban Deca Homes Batangas</title>
<meta name="description" content="{desc}" />
<link rel="canonical" href="{url}" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="Urban Deca Homes Batangas" />
<meta property="og:locale" content="en_PH" />
<meta property="og:url" content="{url}" />
<meta property="og:title" content="{title} · {price_text}" />
<meta property="og:description" content="{cat} at Urban Deca Homes Batangas. {desc}" />
<meta property="og:image" content="{image}" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{title} · {price_text}" />
<meta name="twitter:description" content="{desc}" />
<meta name="twitter:image" content="{image}" />
<meta name="theme-color" content="#003366" />
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" />
<style>
  *{{box-sizing:border-box}}
  body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;background:#f1f5f9;color:#334155;line-height:1.6;-webkit-font-smoothing:antialiased}}
  a{{color:inherit}}
  .hero{{position:relative;overflow:hidden;background:linear-gradient(135deg,#001f3f 0%,#003366 55%,#004080 100%);padding:16px 14px 96px;color:#fff}}
  .blob{{position:absolute;border-radius:9999px;filter:blur(70px);pointer-events:none}}
  .b1{{width:280px;height:280px;background:rgba(241,196,15,.25);top:-90px;right:-60px}} .b2{{width:300px;height:300px;background:rgba(59,130,246,.22);bottom:-150px;left:-90px}}
  .glass-dark{{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px)}}
  .glass-chip{{background:rgba(0,31,63,.45);border:1px solid rgba(255,255,255,.25);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);color:#fff}}
  .bar{{position:relative;z-index:2;max-width:1040px;margin:0 auto;border-radius:16px;padding:11px 14px;display:flex;justify-content:space-between;align-items:center;gap:10px}}
  .brand{{text-decoration:none;font-weight:800;font-size:14px;letter-spacing:-.01em}} .brand span{{color:#f1c40f}}
  .pill{{text-decoration:none;font-size:12px;font-weight:600;padding:7px 12px;border-radius:999px;white-space:nowrap}}
  main{{position:relative;z-index:3;max-width:1040px;margin:-72px auto 0;padding:0 14px}}
  .layout{{display:grid;gap:18px;grid-template-areas:"g" "s" "i"}}
  @media(min-width:900px){{.layout{{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);grid-template-areas:"g s" "i s";align-items:start}} .side{{position:sticky;top:16px}}}}
  .card{{background:#fff;border:1px solid rgba(226,232,240,.8);border-radius:20px;overflow:hidden;box-shadow:0 18px 40px -22px rgba(0,31,63,.35)}}
  .gallery{{grid-area:g}} .side{{grid-area:s}} .info{{grid-area:i;padding:20px 22px 22px}}
  .main-wrap{{position:relative;background:#0f172a}}
  .main-img{{width:100%;aspect-ratio:16/10;object-fit:cover;display:block}}
  .main-wrap:after{{content:"";position:absolute;inset:0;background:linear-gradient(to top,rgba(0,31,63,.55),transparent 40%);pointer-events:none}}
  .tag{{position:absolute;z-index:2;top:12px;font-size:10px;font-weight:800;text-transform:uppercase;letter-spacing:.06em;padding:5px 11px;border-radius:999px}}
  .tag i{{color:#f1c40f;margin-right:4px}} .t-cat{{left:12px}} .t-av{{right:12px;text-transform:none;letter-spacing:0;font-weight:600}}
  .dot{{display:inline-block;width:7px;height:7px;border-radius:9px;background:#34d399;margin-right:5px;vertical-align:middle}}
  .t-off{{background:rgba(220,38,38,.9);border-color:transparent;text-transform:uppercase;font-weight:800}} .t-off .dot{{display:none}}
  .nav{{position:absolute;z-index:2;top:50%;transform:translateY(-50%);width:38px;height:38px;border-radius:999px;cursor:pointer;display:flex;align-items:center;justify-content:center;font-size:13px}}
  .prev{{left:10px}} .next{{right:10px}}
  .count{{position:absolute;z-index:2;bottom:12px;right:12px;font-size:11px;padding:4px 10px;border-radius:999px}}
  .thumbs{{display:flex;gap:8px;padding:10px;overflow-x:auto;background:#f8fafc}}
  .thumbs img{{width:76px;height:56px;flex:0 0 auto;object-fit:cover;border-radius:10px;cursor:pointer;opacity:.6;border:2px solid transparent;transition:opacity .2s}}
  .thumbs img.on,.thumbs img:hover{{opacity:1}} .thumbs img.on{{border-color:#f1c40f}}
  .side-top{{padding:20px 22px 18px}}
  h1{{color:#003366;font-size:clamp(21px,3.4vw,27px);line-height:1.25;margin:0;letter-spacing:-.01em}}
  .bld{{font-size:13px;color:#64748b;margin:6px 0 0}} .bld i{{color:#d4ac0d;margin-right:4px}}
  .price-box{{position:relative;overflow:hidden;margin-top:16px;border-radius:16px;padding:14px 16px;background:linear-gradient(135deg,#003366,#004080);color:#fff}}
  .price-box:before{{content:"";position:absolute;width:140px;height:140px;border-radius:999px;background:rgba(241,196,15,.25);filter:blur(40px);top:-60px;right:-30px}}
  .price-box .lbl{{position:relative;font-size:10px;text-transform:uppercase;letter-spacing:.08em;color:rgba(255,255,255,.65);font-weight:700}}
  .price{{position:relative;margin:2px 0 0;font-size:28px;font-weight:800;line-height:1.2;background:linear-gradient(90deg,#f1c40f,#f39c12);-webkit-background-clip:text;background-clip:text;color:transparent}}
  .price small{{font-size:13px;font-weight:500;color:rgba(255,255,255,.8);-webkit-text-fill-color:rgba(255,255,255,.8)}}
  .owner{{display:flex;align-items:center;gap:11px;margin-top:16px;padding:12px;border:1px solid #e2e8f0;border-radius:14px;background:#f8fafc}}
  .av{{width:40px;height:40px;flex:0 0 auto;border-radius:12px;background:linear-gradient(135deg,#003366,#004080);color:#f1c40f;display:flex;align-items:center;justify-content:center;font-size:16px}}
  .owner small{{display:block;font-size:10px;text-transform:uppercase;letter-spacing:.08em;color:#94a3b8;font-weight:700}} .owner b{{color:#1e293b;font-size:15px}}
  .contact{{display:flex;flex-direction:column;gap:8px;padding:0 22px 20px}}
  .c{{display:flex;align-items:center;justify-content:center;gap:7px;text-decoration:none;font-weight:700;font-size:14px;padding:12px;border-radius:12px;color:#fff;white-space:nowrap;transition:filter .2s,transform .2s}}
  .c:hover{{filter:brightness(1.07);transform:translateY(-1px)}}
  .c-call{{background:linear-gradient(to bottom,#f1c40f,#d4ac0d);color:#003366;box-shadow:0 8px 18px -10px rgba(212,172,13,.9)}}
  .c-sms{{background:#fff;color:#003366;border:1.5px solid #003366}} .c-wa{{background:#25D366}} .c-ms{{background:#0084FF}}
  .side-note{{font-size:11.5px;color:#94a3b8;padding:0 22px 20px;margin:0}}
  @media(max-width:899px){{
    body{{padding-bottom:84px}}
    .contact{{position:fixed;z-index:20;left:0;right:0;bottom:0;flex-direction:row;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:rgba(255,255,255,.78);border-top:1px solid rgba(255,255,255,.9);-webkit-backdrop-filter:blur(18px) saturate(160%);backdrop-filter:blur(18px) saturate(160%);box-shadow:0 -10px 30px -18px rgba(0,31,63,.5)}}
    .c{{flex:1 1 0;padding:11px 6px;font-size:13px}} .c .num{{display:none}}
  }}
  h2{{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:#94a3b8;margin:0 0 8px;font-weight:800}}
  h2:before{{content:"";display:inline-block;width:14px;height:3px;border-radius:3px;background:linear-gradient(90deg,#f1c40f,#f39c12);vertical-align:middle;margin-right:7px}}
  .sec+.sec{{margin-top:22px;padding-top:20px;border-top:1px solid #f1f5f9}}
  .desc{{white-space:pre-line;font-size:15px;margin:0}}
  .incl{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px}}
  .incl span{{font-size:13px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:8px 11px}} .incl i{{color:#d4ac0d;margin-right:6px}}
  .note{{font-size:12px;color:#94a3b8;margin:0}}
  .gone{{display:none;background:#fef2f2;color:#b91c1c;border:1px solid #fecaca;padding:12px 16px;border-radius:14px;margin-bottom:14px;font-size:14px}}
  details{{margin-top:12px;font-size:13px}} summary{{cursor:pointer;color:#94a3b8}}
  textarea{{width:100%;margin-top:8px;padding:10px;border:1px solid #cbd5e1;border-radius:12px;font:inherit}}
  textarea:focus{{outline:none;border-color:#003366;box-shadow:0 0 0 3px rgba(0,51,102,.15)}}
  .rbtn{{margin-top:6px;background:#dc2626;color:#fff;border:0;border-radius:10px;padding:8px 14px;font-weight:700;cursor:pointer}}
  footer{{text-align:center;font-size:12px;color:#94a3b8;padding:28px 16px}} footer a{{color:#94a3b8}}
  @media(prefers-reduced-motion:reduce){{.c,.thumbs img{{transition:none}} .c:hover{{transform:none}}}}
</style>
</head>
<body>
<section class="hero"><div class="blob b1"></div><div class="blob b2"></div>
<div class="bar glass-dark"><a class="brand" href="/">URBAN DECA HOMES <span>BATANGAS</span></a><a class="pill glass-dark" href="/rentals/"><i class="fa-solid fa-arrow-left"></i> All rentals</a></div>
</section>
<main>
<div class="gone" id="gone">This listing is no longer available. <a href="/rentals/">See other units for rent</a></div>
<div class="layout">
<div class="card gallery">
<div class="main-wrap">
<img class="main-img" id="main-img" src="{image}" alt="{title}" />
<span class="tag t-cat glass-chip"><i class="fa-solid {cat_icon}"></i>{cat}</span>
<span class="tag t-av glass-chip" id="avail"><span class="dot"></span><span id="avail-text">Available</span></span>
{nav}
</div>
{thumbs}
</div>
<aside class="card side">
<div class="side-top">
<h1>{title}</h1>
{building}
<div class="price-box"><div class="lbl">Price</div><p class="price">{price} <small>/ {unit}</small></p></div>
<div class="owner"><div class="av"><i class="fa-solid fa-user"></i></div><div><small>Unit owner</small><b>{owner}</b></div></div>
</div>
<div class="contact">{contacts}</div>
<p class="side-note">Please talk to the owner directly about booking and payment.</p>
</aside>
<div class="card info">
<div class="sec"><h2>Description</h2><p class="desc">{description}</p></div>
{inclusions}
<div class="sec"><p class="note">Listed by the unit owner and reviewed before publishing. This website does not handle bookings or payments.</p>
<details><summary>Report this listing</summary>
<form id="report"><textarea name="reason" rows="3" maxlength="500" required placeholder="What is wrong with this listing?"></textarea>
<input name="website" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" />
<button class="rbtn" type="submit">Send report</button> <span id="report-msg" style="font-size:12px"></span></form></details></div>
</div>
</div>
</main>
<footer>&copy; Urban Deca Homes Batangas &middot; <a href="/rentals/">Units for Rent</a> &middot; <a href="/owner/">List your unit</a></footer>
<script>
(function () {{
  var thumbs = [].slice.call(document.querySelectorAll('.thumbs img')), main = document.getElementById('main-img'), idx = 0;
  function show(i) {{
    if (!thumbs.length) return;
    idx = (i + thumbs.length) % thumbs.length; main.src = thumbs[idx].src;
    thumbs.forEach(function (x, k) {{ x.classList.toggle('on', k === idx); }});
    var c = document.getElementById('pc'); if (c) c.textContent = (idx + 1) + ' / ' + thumbs.length;
  }}
  thumbs.forEach(function (t, k) {{ t.onclick = function () {{ show(k); }}; }});
  var p = document.querySelector('.prev'), n = document.querySelector('.next');
  if (p) p.onclick = function () {{ show(idx - 1); }};
  if (n) n.onclick = function () {{ show(idx + 1); }};
  var H = {{ apikey: '{key}' }};
  fetch('{sb}/rest/v1/rental_listings?select=available&slug=eq.{slug_q}', {{ headers: H }}).then(function (r) {{ return r.json(); }}).then(function (d) {{
    if (!Array.isArray(d)) return;
    if (!d.length) {{ document.getElementById('gone').style.display = 'block'; document.querySelector('.contact').style.display = 'none'; return; }}
    if (!d[0].available) {{ document.getElementById('avail-text').textContent = 'Fully booked'; document.getElementById('avail').classList.add('t-off'); main.style.filter = 'grayscale(1)'; }}
  }}).catch(function () {{}});
  document.getElementById('report').onsubmit = function (ev) {{
    ev.preventDefault(); var f = ev.target, m = document.getElementById('report-msg');
    fetch('{sb}/functions/v1/rentals-notify', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json', apikey: '{key}' }},
      body: JSON.stringify({{ action: 'report', id: '{id}', reason: f.reason.value, website: f.website.value }}) }})
      .then(function (r) {{ return r.json(); }}).then(function (d) {{ m.textContent = d.ok ? 'Thank you. We will check this listing.' : (d.error || 'Could not send. Please try again.'); if (d.ok) f.reason.value = ''; }})
      .catch(function () {{ m.textContent = 'Could not send. Please try again.'; }});
  }};
}})();
</script>
</body>
</html>
"""


def build():
    rows = get("rental_listings?select=id,slug,category,title,building,price,price_unit,description,inclusions,photos,"
               "owner_name,phone,messenger,whatsapp,approved_at&order=approved_at.desc")
    RENTALS.mkdir(exist_ok=True)
    keep = set()
    for r in rows:
        slug = r.get("slug") or ""
        if not SLUG_RE.match(slug):
            continue
        photos = [p for p in (r.get("photos") or []) if re.match(r"^https://", p or "")]
        image = photos[0] if photos else ""
        desc_one = re.sub(r"\s+", " ", r.get("description") or "").strip()
        desc = desc_one if len(desc_one) <= 180 else desc_one[:180].rstrip() + "…"
        unit = UNIT.get(r.get("price_unit"), "")
        thumbs = ""
        if len(photos) > 1:
            thumbs = '<div class="thumbs">' + "".join(
                '<img src="%s" alt="Photo %d"%s loading="lazy" />' % (e(p), i + 1, ' class="on"' if i == 0 else "") for i, p in enumerate(photos)) + "</div>"
        incl = r.get("inclusions") or []
        nav = ""
        if len(photos) > 1:
            nav = ('<button class="nav prev glass-chip" type="button" aria-label="Previous photo"><i class="fa-solid fa-chevron-left"></i></button>'
                   '<button class="nav next glass-chip" type="button" aria-label="Next photo"><i class="fa-solid fa-chevron-right"></i></button>'
                   '<span class="count glass-chip" id="pc">1 / %d</span>' % len(photos))
        page = PAGE.format(
            title=e(r["title"]), cat=e(CAT.get(r["category"], "")), url=f"{SITE}/rentals/{slug}/",
            price_text=e(f"{peso(r['price'])} / {unit}"), desc=e(desc), image=e(image), thumbs=thumbs,
            building=f'<p class="bld"><i class="fa-solid fa-building"></i>{e(r["building"])}</p>' if r.get("building") else "",
            cat_icon=CAT_ICON.get(r["category"], "fa-house"), nav=nav,
            price=peso(r["price"]), unit=e(unit), description=e(r.get("description")), owner=e(r.get("owner_name")),
            inclusions=('<div class="sec"><h2>Inclusions</h2><div class="incl">' + "".join(f'<span><i class="fa-solid fa-check"></i>{e(x)}</span>' for x in incl) + "</div></div>") if incl else "",
            contacts=contacts_html(r), key=PUBLISHABLE_KEY, sb=SUPABASE_URL, slug_q=quote(slug), id=e(r["id"]))
        d = RENTALS / slug
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(page, encoding="utf-8")
        keep.add(slug)
    # remove pages of listings that were deleted or hidden
    for d in RENTALS.iterdir():
        if d.is_dir() and d.name not in keep:
            f = d / "index.html"
            if f.exists() and GENERATED_MARK in f.read_text(encoding="utf-8", errors="ignore"):
                shutil.rmtree(d)
    update_sitemap(sorted(keep))
    print(f"built {len(keep)} rental pages")


def update_sitemap(slugs):
    sm = ROOT / "sitemap.xml"
    text = sm.read_text(encoding="utf-8")
    text = re.sub(r"\s*<!-- rentals:start -->.*?<!-- rentals:end -->", "", text, flags=re.S)
    block = "\n  <!-- rentals:start -->\n  <url>\n    <loc>" + SITE + "/rentals/</loc>\n    <priority>0.7</priority>\n  </url>" + "".join(
        f"\n  <url>\n    <loc>{SITE}/rentals/{s}/</loc>\n    <priority>0.5</priority>\n  </url>" for s in slugs) + "\n  <!-- rentals:end -->"
    text = text.replace("\n</urlset>", block + "\n</urlset>")
    sm.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    build()

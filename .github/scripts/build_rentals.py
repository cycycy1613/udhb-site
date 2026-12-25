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
        btns.append(f'<a class="c c-call" href="tel:+{n}"><i class="fa-solid fa-phone"></i> Call {e(r["phone"])}</a>')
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
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" />
<style>
  *{{box-sizing:border-box}} body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;background:#f1f5f9;color:#334155;line-height:1.6}}
  header{{background:#003366;color:#fff;padding:13px 16px;display:flex;justify-content:space-between;align-items:center;gap:10px}}
  header a{{color:#fff;text-decoration:none;font-weight:700;font-size:14px}} header span{{color:#f1c40f}} header .back{{font-weight:500;font-size:12px;opacity:.9}}
  main{{max-width:900px;margin:18px auto;padding:0 12px}}
  .card{{background:#fff;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.06)}}
  .main-img{{width:100%;aspect-ratio:16/10;object-fit:cover;display:block;background:#0f172a}}
  .thumbs{{display:flex;gap:6px;padding:8px;overflow-x:auto;background:#f8fafc;border-bottom:1px solid #e2e8f0}}
  .thumbs img{{width:72px;height:54px;object-fit:cover;border-radius:6px;cursor:pointer;opacity:.75;border:2px solid transparent}} .thumbs img.on{{opacity:1;border-color:#003366}}
  .body{{padding:18px 20px 22px}}
  .badges{{display:flex;flex-wrap:wrap;gap:6px}} .b{{font-size:10px;font-weight:800;text-transform:uppercase;letter-spacing:.05em;padding:3px 8px;border-radius:4px;background:#003366;color:#fff}}
  .b-off{{background:#dc2626}} .b-ok{{background:#059669}}
  h1{{color:#003366;font-size:clamp(21px,4vw,28px);line-height:1.25;margin:8px 0 2px}}
  .bld{{font-size:13px;color:#64748b}} .price{{font-size:24px;font-weight:800;color:#003366;margin:10px 0 0}} .price small{{font-size:13px;color:#64748b;font-weight:500}}
  h2{{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:#94a3b8;margin:20px 0 6px}}
  .desc{{white-space:pre-line;font-size:15px}} .owner{{margin-top:14px;font-size:14px;color:#475569}} .owner b{{color:#1e293b}}
  .incl{{display:flex;flex-wrap:wrap;gap:6px}} .incl span{{font-size:12px;background:#f1f5f9;border:1px solid #e2e8f0;border-radius:999px;padding:4px 10px}}
  .contact{{position:sticky;bottom:0;background:#fff;border-top:1px solid #e2e8f0;padding:12px 20px;display:flex;flex-wrap:wrap;gap:8px}}
  .c{{flex:1 1 140px;text-align:center;text-decoration:none;font-weight:700;font-size:14px;padding:11px 12px;border-radius:8px;color:#fff;white-space:nowrap}}
  .c-call{{background:#003366}} .c-sms{{background:#475569}} .c-wa{{background:#25D366}} .c-ms{{background:#0084FF}}
  .note{{font-size:12px;color:#94a3b8;margin-top:14px}} .gone{{display:none;background:#fef2f2;color:#b91c1c;border:1px solid #fecaca;padding:10px 14px;border-radius:8px;margin-bottom:12px;font-size:14px}}
  details{{margin-top:14px;font-size:13px}} summary{{cursor:pointer;color:#94a3b8}} textarea{{width:100%;margin-top:8px;padding:8px;border:1px solid #cbd5e1;border-radius:6px;font:inherit}}
  .rbtn{{margin-top:6px;background:#dc2626;color:#fff;border:0;border-radius:6px;padding:7px 12px;font-weight:700;cursor:pointer}}
  footer{{text-align:center;font-size:12px;color:#94a3b8;padding:20px}} footer a{{color:#94a3b8}}
</style>
</head>
<body>
<header><a href="/">URBAN DECA HOMES <span>BATANGAS</span></a><a class="back" href="/rentals/"><i class="fa-solid fa-arrow-left"></i> All rentals</a></header>
<main>
<div class="gone" id="gone">This listing is no longer available. <a href="/rentals/">See other units for rent</a></div>
<div class="card">
<img class="main-img" id="main-img" src="{image}" alt="{title}" />
{thumbs}
<div class="body">
<div class="badges"><span class="b">{cat}</span><span class="b b-ok" id="avail">Available</span></div>
<h1>{title}</h1>
{building}
<p class="price">{price} <small>/ {unit}</small></p>
<h2>Description</h2>
<div class="desc">{description}</div>
<p class="owner">Unit owner: <b>{owner}</b></p>
{inclusions}
<p class="note">Listed by the unit owner and reviewed before publishing. Please talk to the owner directly about booking and payment. This website does not handle bookings or payments.</p>
<details><summary>Report this listing</summary>
<form id="report"><textarea name="reason" rows="3" maxlength="500" required placeholder="What is wrong with this listing?"></textarea>
<input name="website" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" />
<button class="rbtn" type="submit">Send report</button> <span id="report-msg" style="font-size:12px"></span></form></details>
</div>
<div class="contact">{contacts}</div>
</div>
</main>
<footer>&copy; Urban Deca Homes Batangas &middot; <a href="/rentals/">Units for Rent</a> &middot; <a href="/owner/">List your unit</a></footer>
<script>
(function () {{
  var thumbs = document.querySelectorAll('.thumbs img');
  thumbs.forEach(function (t) {{ t.onclick = function () {{ document.getElementById('main-img').src = t.src; thumbs.forEach(function (x) {{ x.classList.toggle('on', x === t); }}); }}; }});
  var H = {{ apikey: '{key}' }};
  fetch('{sb}/rest/v1/rental_listings?select=available&slug=eq.{slug_q}', {{ headers: H }}).then(function (r) {{ return r.json(); }}).then(function (d) {{
    if (!Array.isArray(d)) return;
    if (!d.length) {{ document.getElementById('gone').style.display = 'block'; document.querySelector('.contact').style.display = 'none'; return; }}
    if (!d[0].available) {{ var a = document.getElementById('avail'); a.textContent = 'Fully booked'; a.className = 'b b-off'; }}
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
        page = PAGE.format(
            title=e(r["title"]), cat=e(CAT.get(r["category"], "")), url=f"{SITE}/rentals/{slug}/",
            price_text=e(f"{peso(r['price'])} / {unit}"), desc=e(desc), image=e(image), thumbs=thumbs,
            building=f'<p class="bld"><i class="fa-solid fa-building" style="color:#f1c40f"></i> {e(r["building"])}</p>' if r.get("building") else "",
            price=peso(r["price"]), unit=e(unit), description=e(r.get("description")), owner=e(r.get("owner_name")),
            inclusions=('<h2>Inclusions</h2><div class="incl">' + "".join(f"<span>{e(x)}</span>" for x in incl) + "</div>") if incl else "",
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

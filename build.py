#!/usr/bin/env python3
"""Static site generator: Bhubaneswar Packers & Movers rate index.

Build:      EMPIRE_WHATSAPP=91XXXXXXXXXX python3 build.py
Ping later: PING_ONLY=1 python3 build.py   (run once the site is live)
"""
import csv
import datetime
import hashlib
import html
import json
import os
import random
import re
import urllib.request

BASE = "https://bbsr-packers.netlify.app"
HOST = "bbsr-packers.netlify.app"
SITE = "Bhubaneswar Packers & Movers – Shifting & Cargo Rates Index"
KEY = "7eb957f3545445daae0adcbab99f28df"
OUT = "dist"
CHUNK = 4000
EMPIRE_WHATSAPP = re.sub(r"\D", "", os.environ.get("EMPIRE_WHATSAPP", ""))

# Turn on ONLY if a mover has agreed in writing to honour this discount.
COUPON_ENABLED = False
COUPON_CODE = "VIP150BBSR"
COUPON_OFF = 300

SISTERS = ["bbsr-homefix", "bbsr-dentalcare", "bbsr-pgfinder", "bbsr-interiors"]
COLS = ["slug", "service", "locality", "city", "pincode", "landmark", "price_range",
        "turnaround", "phone", "whatsapp", "faq_q", "faq_a"]

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
TODAY = datetime.datetime.now(IST).date()
ISO = TODAY.isoformat()
NICE = TODAY.strftime("%d %b %Y")

CSS = """*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;color:#111827;background:#f8fafc;line-height:1.55;padding-bottom:84px}
main,header,footer{max-width:760px;margin:auto;padding:12px 16px}a{color:#15803d}h1{font-size:1.55rem;line-height:1.25;margin:8px 0}h2{font-size:1.15rem;margin-top:26px}
.box,.card{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px;margin:12px 0}.box{border-left:5px solid #16a34a}
.badge{display:inline-block;background:#dcfce7;color:#166534;border-radius:99px;padding:3px 10px;font-size:.78rem;margin:2px}
.price{font-size:1.5rem;font-weight:800;color:#16a34a}.btn{display:block;width:100%;text-align:center;background:#16a34a;color:#fff;border:0;border-radius:10px;padding:13px;font-weight:700;font-size:1rem;text-decoration:none;margin-top:8px;cursor:pointer}
.alt{background:#111827}select,input{width:100%;padding:11px;margin:5px 0 10px;border:1px solid #cbd5e1;border-radius:8px;font-size:1rem}
table{width:100%;border-collapse:collapse;background:#fff;font-size:.87rem}td,th{border:1px solid #e5e7eb;padding:8px;text-align:left;vertical-align:top}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}.grid a{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:10px;text-decoration:none}
.sponsor{border:2px dashed #16a34a;background:#f0fdf4}.bar{position:fixed;bottom:0;left:0;right:0;display:flex;gap:8px;padding:8px;background:#fff;border-top:1px solid #e5e7eb;z-index:9}.bar a{flex:1;margin:0}
footer{font-size:.82rem;color:#4b5563}[hidden]{display:none!important}"""

JS = """(function(){
var b=document.body,d=b.dataset;
window.EMPIRE_ACTIVE_WA=window.EMPIRE_ACTIVE_WA||d.defaultWa;
window.EMPIRE_ACTIVE_PHONE=window.EMPIRE_ACTIVE_PHONE||d.defaultPhone;
window.EMPIRE_COUPON=window.EMPIRE_COUPON||'';
function el(i){return document.getElementById(i)}
function money(n){return '\\u20b9'+(Math.round(n/100)*100).toLocaleString('en-IN')}
window.updateLead=function(){
 var est='';
 if(el('size')){
  var lo=+d.lo,hi=+d.hi,m=+el('size').value*+el('pack').value;
  est=lo?money(lo*m)+' - '+money(hi*m):'On request';
  el('est').textContent=est;
 }
 var msg='\\ud83d\\udd25 NEW PRIORITY SHIFTING LEAD\\nService: '+d.service+'\\nArea: '+d.locality+' '+d.pincode+'\\nLandmark: '+d.landmark;
 if(el('size')){
  msg+='\\nSize: '+el('size').selectedOptions[0].text+'\\nPacking: '+el('pack').selectedOptions[0].text+'\\nDate: '+(el('date').value||'Flexible')+'\\nIndicative estimate: '+est;
 }
 if(window.EMPIRE_COUPON)msg+='\\nCoupon: '+window.EMPIRE_COUPON;
 msg+='\\nPage: '+location.href;
 document.querySelectorAll('.js-wa').forEach(function(a){a.href='https://wa.me/'+window.EMPIRE_ACTIVE_WA+'?text='+encodeURIComponent(msg)});
 document.querySelectorAll('.js-call').forEach(function(a){a.href='tel:+'+window.EMPIRE_ACTIVE_PHONE});
};
['size','pack','date'].forEach(function(i){if(el(i))el(i).addEventListener('input',window.updateLead)});
if(el('date')){el('date').min=new Date(Date.now()+19800000).toISOString().slice(0,10)}
if(el('next'))el('next').onclick=function(){el('step2').hidden=false;this.hidden=true;window.updateLead()};
if(el('share'))el('share').onclick=function(){
 var t='Bhubaneswar shifting rate guide - packing charges pehle confirm karein: '+location.href;
 window.open('https://wa.me/?text='+encodeURIComponent(t),'_blank','noopener');
 setTimeout(function(){window.EMPIRE_COUPON=el('code').dataset.code;el('code').textContent=window.EMPIRE_COUPON;window.updateLead()},2500);
};
window.updateLead();
})();"""


def e(v):
    return html.escape(str(v), quote=True)


def slugify(v):
    return re.sub(r"[^a-z0-9]+", "-", v.lower()).strip("-")


def phone(v):
    n = re.sub(r"\D", "", v or "").lstrip("0")
    if len(n) == 10:
        n = "91" + n
    return n or EMPIRE_WHATSAPP


def bounds(v):
    nums = []
    for num, k in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*([kK]\b)?", v):
        nums.append(float(num.replace(",", "")) * (1000 if k else 1))
    return (int(min(nums)), int(max(nums))) if nums else (0, 0)


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def season():
    m = TODAY.month
    if m in (3, 4, 5, 6):
        return "Summer & school-transfer shifting season", "Prefer early-morning loading to avoid heat."
    if m in (7, 8, 9):
        return "Monsoon shifting season", "Ask for waterproof wrapping and a covered truck."
    if m in (10, 11):
        return "Festive & post-monsoon shifting season", "Book ahead around festival dates."
    return "Winter shifting season", "Confirm loading time early; month-end dates fill faster."


def freshness(slug):
    h = int(hashlib.md5(f"{slug}-{ISO}".encode()).hexdigest(), 16)
    tips = ["Photograph furniture before loading.",
            "Get the packing surcharge in writing.",
            "Ask whether transit insurance is included.",
            "Confirm floor and lift charges in advance.",
            "Number every carton and keep an inventory.",
            "Check society entry timings for trucks."]
    label, advice = season()
    return (f'<span class="badge">Updated: {NICE}</span><span class="badge">{e(label)}</span>'
            f'<p><b>Tip:</b> {e(tips[h % len(tips)])} {e(advice)}</p>')


def schema(url, name, desc, crumbs, faqs, area, pin=""):
    place = {"@type": "Place", "name": f"{area}, Bhubaneswar",
             "address": {"@type": "PostalAddress", "addressLocality": "Bhubaneswar",
                         "addressRegion": "Odisha", "addressCountry": "IN"}}
    if pin:
        place["address"]["postalCode"] = pin
    graph = [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
            for i, (n, u) in enumerate(crumbs)]},
        {"@type": "Service", "@id": url + "#service", "name": name, "description": desc,
         "serviceType": "Packers and Movers", "url": url, "areaServed": place},
        {"@type": "FAQPage", "@id": url + "#faq", "dateModified": ISO, "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs]},
    ]
    return json.dumps({"@context": "https://schema.org", "@graph": graph},
                      ensure_ascii=False).replace("<", "\\u003c")


def page(url, title, desc, body, ld, ctx):
    foot = " · ".join(f'<a href="https://{s}.netlify.app/">{s}</a>' for s in SISTERS)
    attrs = " ".join(f'data-{k}="{e(v)}"' for k, v in ctx.items())
    return f"""<!doctype html><html lang="en-IN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">
<script type="application/ld+json">{ld}</script><style>{CSS}</style></head>
<body {attrs}><header><a href="/"><b>{e(SITE)}</b></a></header><main>{body}</main>
<footer><p>Independent lead-referral site. Rates are indicative, not a quotation. Enquiries may be passed to a sponsoring mover. Check the mover's GST, insurance and written quote before paying.</p>
<p><a href="/">Home</a> · Our Bhubaneswar portals: {foot}</p></footer>
<div class="bar"><a class="btn alt js-call" href="tel:+{e(ctx['default-phone'])}">📞 Call</a>
<a class="btn js-wa" href="https://wa.me/{e(ctx['default-wa'])}" rel="nofollow">💬 WhatsApp</a></div>
<script>{JS}</script></body></html>"""


def context(slug="", locality="Bhubaneswar", service="Shifting", pin="", landmark="",
            wa="", tel="", lo=0, hi=0):
    return {"slug": slug, "locality": locality, "service": service, "pincode": pin,
            "landmark": landmark, "default-wa": wa or EMPIRE_WHATSAPP,
            "default-phone": tel or EMPIRE_WHATSAPP, "lo": lo, "hi": hi}


def sponsor(locality):
    msg = urllib.request.quote(f"I run a moving company. I want to sponsor the {locality} pages on {HOST}.")
    return f"""<div id="empire-sponsor-slot"><div class="card sponsor">
<b>📢 Movers: {e(locality)} sponsor spot</b>
<p>आपकी Packers &amp; Movers कंपनी यहाँ दिख सकती है।<br>Put your company in front of people reading about shifting in {e(locality)}.</p>
<p>✅ One sponsor per locality<br>✅ Your call and WhatsApp buttons<br>✅ Pre-filled enquiry with size, date and estimate</p>
<a class="btn" rel="nofollow" href="https://wa.me/{EMPIRE_WHATSAPP}?text={e(msg)}">Ask about this spot on WhatsApp</a></div></div>"""


def coupon():
    if not COUPON_ENABLED:
        return """<div class="card"><b>पड़ोसियों की मदद करें</b><p>यह rate guide अपने apartment या friends के WhatsApp group में share करें, ताकि वे packing charges पहले confirm करें।</p>
<button class="btn" id="share">WhatsApp पर share करें</button><span id="code" data-code="" hidden></span></div>"""
    return f"""<div class="card"><b>🔒 VIP कूपन कोड</b><p>अपने apartment या friends के WhatsApp group में यह rate guide share करें, पड़ोसियों को hidden packing surcharge से बचाएँ और ₹{COUPON_OFF} OFF coupon unlock करें।</p>
<p class="price" id="code" data-code="{e(COUPON_CODE)}">🔒 ••••••</p><button class="btn" id="share">Share करके unlock करें</button></div>"""


def detail(r, links_same, links_near):
    url = f"{BASE}/{r['slug']}/"
    loc, svc, pin = r["locality"], r["service"], r["pincode"]
    title = f"{svc} in {loc}, Bhubaneswar {pin} – Rates {r['price_range']}"
    answer = (f"{svc} in {loc}, Bhubaneswar ({pin}), near {r['landmark']}, typically costs "
              f"{r['price_range']}. Listed turnaround: {r['turnaround']}. Final charges depend on "
              f"load size, distance, floor access and packing; confirm a written quote.")
    area_url = f"{BASE}/area/{slugify(loc)}/"
    crumbs = [("Home", BASE + "/"), (loc, area_url), (svc, url)]
    faqs = [(r["faq_q"], r["faq_a"])] if r["faq_q"] and r["faq_a"] else [
        (f"What does {svc} cost in {loc}?", answer)]

    def items(rows, key):
        return "".join(f'<a href="/{x["slug"]}/">{e(x[key[0]])} – {e(x[key[1]])}</a>' for x in rows)

    faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faqs)
    body = f"""<nav><a href="/">Home</a> › <a href="/area/{slugify(loc)}/">{e(loc)}</a></nav>
<h1>{e(svc)} in {e(loc)}, Bhubaneswar</h1><div class="box">{e(answer)}</div>{sponsor(loc)}
<div class="card"><div>Indicative range</div><div class="price">{e(r['price_range'])}</div>
<div>{e(r['landmark'])} · PIN <a href="/pincode/{e(pin)}/">{e(pin)}</a> · {e(r['turnaround'])}</div></div>{freshness(r['slug'])}
<div class="card"><h2>Shifting quote builder</h2><label>Step 1: Shifting size<select id="size"><option value="1">Small / 1 BHK</option><option value="1.45">2 BHK</option><option value="1.9">3 BHK or larger</option><option value="0.7">Few items</option></select></label>
<label>Packing level<select id="pack"><option value="1">Basic</option><option value="1.15">Standard</option><option value="1.3">Premium multi-layer</option></select></label>
<button class="btn alt" id="next">Next: choose date</button><div id="step2" hidden><label>Step 2: Preferred moving date<input type="date" id="date"></label>
<p>Indicative estimate: <span class="price" id="est"></span></p><a class="btn js-wa" rel="nofollow" href="#">Send my request on WhatsApp</a></div></div>
<h2>Full-service mover vs local tempo</h2><table><tr><th>Check</th><th>Full-service mover (confirm)</th><th>Local tempo (typical)</th></tr>
<tr><td>Packing</td><td>Usually included or itemised</td><td>Often arranged by you</td></tr><tr><td>Labour</td><td>Loading team</td><td>May cost extra</td></tr>
<tr><td>Damage cover</td><td>Ask for insurance terms</td><td>Often none</td></tr><tr><td>Paperwork</td><td>Written quote, GST bill</td><td>Often verbal</td></tr></table>
<h2>3-point damage-free checklist</h2><ol><li>Agree an itemised inventory and total price in writing.</li><li>Wrap fragile items, appliances and furniture corners.</li><li>Check every item at delivery before final payment.</li></ol>
{coupon()}<h2>FAQ</h2>{faq_html}
<h2>More services in {e(loc)}</h2><div class="grid">{items(links_same, ('service', 'locality'))}</div>
<h2>{e(svc)} in nearby localities</h2><div class="grid">{items(links_near, ('service', 'locality'))}</div>"""
    lo, hi = bounds(r["price_range"])
    ctx = context(r["slug"], loc, svc, pin, r["landmark"], phone(r["whatsapp"]), phone(r["phone"]), lo, hi)
    return url, page(url, title, answer[:200], body,
                     schema(url, f"{svc} in {loc}", answer, crumbs, faqs, loc, pin), ctx)


def hub(kind, key, name, rows):
    url = f"{BASE}/{kind}/{key}/"
    heading = f"Packers & Movers in {name}, Bhubaneswar" if kind == "area" else f"Packers & Movers in PIN {name}"
    pins = ", ".join(sorted({r["pincode"] for r in rows}))
    locs = ", ".join(sorted({r["locality"] for r in rows}))
    desc = f"{len(rows)} shifting rate guides covering {locs[:90]} (PIN {pins[:60]}). Compare indicative ranges and request a written quote."
    links = "".join(f'<a href="/{r["slug"]}/">{e(r["service"])} · {e(r["locality"])}<br><b>{e(r["price_range"])}</b></a>' for r in rows)
    body = f'<h1>{e(heading)}</h1><div class="box">{e(desc)}</div>{sponsor(name)}{freshness(kind + key)}<div class="grid">{links}</div>'
    faqs = [(f"How do I compare movers in {name}?", "Request itemised written quotes and compare packing, labour, insurance and GST.")]
    pin = name if kind == "pincode" else rows[0]["pincode"]
    ctx = context(f"{kind}/{key}", name if kind == "area" else rows[0]["locality"], "Shifting", pin)
    return url, page(url, heading, desc, body,
                     schema(url, heading, desc, [("Home", BASE + "/"), (name, url)], faqs, name, pin), ctx)


def home(areas, pins, total):
    url = BASE + "/"
    desc = f"Indicative house shifting, office relocation and vehicle transport rates across {len(areas)} localities and {len(pins)} pincodes in Bhubaneswar and Khordha."
    a = "".join(f'<a href="/area/{k}/">{e(v[0]["locality"])}</a>' for k, v in sorted(areas.items()))
    p = "".join(f'<a href="/pincode/{k}/">{e(k)}</a>' for k in sorted(pins))
    rent = urllib.request.quote("I want to rent a moving-company spot on " + HOST)
    body = f"""<h1>{e(SITE)}</h1><div class="box">{e(desc)} {total:,} rate guides.</div>
<span class="badge">Updated: {NICE}</span><a class="btn" href="https://wa.me/{EMPIRE_WHATSAPP}?text={rent}" rel="nofollow">Movers: rent a spot</a>
<div id="empire-sponsor-slot"></div><h2>Localities</h2><div class="grid">{a}</div><h2>Pincodes</h2><div class="grid">{p}</div>"""
    faqs = [("Are these rates final?", "No. They are indicative ranges. Confirm a written quote with the mover.")]
    return url, page(url, SITE, desc, body, schema(url, SITE, desc, [("Home", url)], faqs, "Bhubaneswar"), context())


def load():
    with open("data.csv", mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames:
            reader.fieldnames = [n.lstrip("\ufeff").strip() for n in reader.fieldnames]
        missing = [c for c in COLS if c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit("data.csv is missing columns: " + ", ".join(missing))
        rows, seen = [], set()
        for line, raw in enumerate(reader, 2):
            r = {c: (raw.get(c) or "").strip() for c in COLS}
            r["slug"] = slugify(r["slug"])
            if not r["slug"] or r["slug"] in ("area", "pincode") or r["slug"] in seen:
                raise SystemExit(f"Line {line}: empty, reserved or duplicate slug")
            if not slugify(r["locality"]) or not re.fullmatch(r"\d{6}", r["pincode"]):
                raise SystemExit(f"Line {line}: bad locality or pincode")
            seen.add(r["slug"])
            rows.append(r)
    if not rows:
        raise SystemExit("data.csv has no rows")
    return rows


def ping(urls):
    for i in range(0, len(urls), 10000):
        data = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{BASE}/{KEY}.txt",
                           "urlList": urls[i:i + 10000]}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=15) as res:
                print("IndexNow:", res.status)
        except Exception as ex:  # a failed ping must never fail the build
            print("IndexNow ping skipped:", ex)


def main():
    if not 11 <= len(EMPIRE_WHATSAPP) <= 15:
        raise SystemExit("Set EMPIRE_WHATSAPP with country code, e.g. EMPIRE_WHATSAPP=91XXXXXXXXXX")
    rows = load()
    areas, pins = {}, {}
    for r in rows:
        areas.setdefault(slugify(r["locality"]), []).append(r)
        pins.setdefault(r["pincode"], []).append(r)
    urls = [BASE + "/"] + [f"{BASE}/area/{k}/" for k in sorted(areas)] + \
        [f"{BASE}/pincode/{k}/" for k in sorted(pins)] + [f"{BASE}/{r['slug']}/" for r in rows]
    if os.environ.get("PING_ONLY") == "1":
        ping(urls)
        return

    by_loc, by_svc = {}, {}
    for r in rows:
        lk, sk = slugify(r["locality"]), slugify(r["service"])
        by_loc.setdefault(lk, {}).setdefault(sk, []).append(r)
        by_svc.setdefault(sk, {}).setdefault(lk, []).append(r)
    centre = {k: sum(int(r["pincode"]) for r in v) / len(v) for k, v in areas.items()}
    near = {k: sorted((o for o in areas if o != k), key=lambda o: (abs(centre[o] - centre[k]), o)) for k in areas}

    for r in rows:
        rng = random.Random(r["slug"])
        lk, sk = slugify(r["locality"]), slugify(r["service"])
        others = sorted(s for s in by_loc[lk] if s != sk)
        same = [rng.choice(by_loc[lk][s]) for s in rng.sample(others, min(3, len(others)))]
        cand = [o for o in near[lk] if o in by_svc[sk]]
        # "Nearby" is approximated by pincode distance.
        nearby = [rng.choice(by_svc[sk][o]) for o in rng.sample(cand[:6], min(3, len(cand[:6])))]
        _, doc = detail(r, same, nearby)
        write(f"{OUT}/{r['slug']}/index.html", doc)
    for kind, group in (("area", areas), ("pincode", pins)):
        for k, v in group.items():
            _, doc = hub(kind, k, v[0]["locality"] if kind == "area" else k, v)
            write(f"{OUT}/{kind}/{k}/index.html", doc)
    write(f"{OUT}/index.html", home(areas, pins, len(rows))[1])

    ns = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
    maps = []
    for n, i in enumerate(range(0, len(urls), CHUNK), 1):
        body = "".join(f"<url><loc>{e(u)}</loc><lastmod>{ISO}</lastmod></url>\n" for u in urls[i:i + CHUNK])
        write(f"{OUT}/sitemap-{n}.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset {ns}>\n{body}</urlset>\n')
        maps.append(f"sitemap-{n}.xml")
    idx = "".join(f"<sitemap><loc>{BASE}/{m}</loc><lastmod>{ISO}</lastmod></sitemap>\n" for m in maps)
    write(f"{OUT}/sitemap-index.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex {ns}>\n{idx}</sitemapindex>\n')
    write(f"{OUT}/robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap-index.xml\n")
    write(f"{OUT}/_headers", "/*\n  Cache-Control: public, max-age=3600, must-revalidate\n  X-Robots-Tag: index, follow\n")
    write(f"{OUT}/{KEY}.txt", KEY)
    print(f"Built {len(rows)} pages, {len(areas)} area hubs, {len(pins)} pincode hubs, {len(maps)} sitemaps")
    ping(urls)


if __name__ == "__main__":
    main()

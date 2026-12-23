#!/usr/bin/env python3
"""Printable one-page prayer guides for the prayer posts and Psalms pages.

Same layout as the Sunday sermon notes (Bodoni Moda, Cormorant Garamond, Montserrat) in GateCity green.
Every word comes from the page itself: posts/*.html, psalms_data.py, psalms_web.json.
Output: assets/pdf/prayers/<slug>.pdf. build.py adds the download buttons.

Run:  python3 tools/make_prayer_pdfs.py <folder with node_modules/@fontsource*> [slug ...]
Needs: playwright (chromium), Montserrat installed. PDFs are cached 7 days on the CDN: rename a file if you change it.
"""
import base64, html as H, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "assets/pdf/prayers")
FONTS = os.path.join(sys.argv[1], "node_modules")

def b64(p):
    return base64.b64encode(open(p, "rb").read()).decode()

def face(name, path, weight, style="normal"):
    return "@font-face{font-family:'%s';font-weight:%s;font-style:%s;src:url(data:font/woff2;base64,%s)}" % (name, weight, style, b64(os.path.join(FONTS, path)))

CSS = (face("Bodoni", "@fontsource-variable/bodoni-moda/files/bodoni-moda-latin-wght-normal.woff2", "400 900")
       + face("Cormorant", "@fontsource/cormorant-garamond/files/cormorant-garamond-latin-500-italic.woff2", 500, "italic") + """
@page{size:letter;margin:0}*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact}
body{width:8.5in;height:11in;font-family:Montserrat;color:#0E1A13;font-size:var(--fs);line-height:1.45;font-weight:500}
.page{width:8.5in;height:11in;padding:.42in .5in .38in;display:flex;flex-direction:column}
.eb{font-weight:700;font-size:7.4pt;letter-spacing:.18em;text-transform:uppercase;color:#1C6E47}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:.3in}
.top img{width:1.35in;margin-top:2pt}
h1{font-family:Bodoni;font-weight:600;font-size:25pt;line-height:1.08;text-transform:uppercase;letter-spacing:.02em;margin-top:4pt;color:#183828}
.sub{font-family:Cormorant;font-style:italic;font-size:15pt;margin-top:3pt;color:#1C6E47}
.big{background:#EAF3EE;border-top:2pt solid #1C6E47;padding:9pt 12pt 11pt;margin:11pt 0 0}
.big p{font-family:Cormorant;font-style:italic;font-size:var(--big);line-height:1.28;margin-top:3pt}
h2{font-family:Bodoni;font-weight:500;font-size:13pt;letter-spacing:.05em;text-transform:uppercase;margin:12pt 0 6pt;color:#183828}
.name{display:flex;gap:8pt;align-items:flex-end;margin-top:12pt}.name i{flex:1;border-bottom:.8pt solid #7d9186;height:12pt}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:6pt 8pt;flex:1;grid-auto-rows:1fr}
.grid.one{grid-template-columns:1fr}
.c{background:#F5F5F1;border-top:1.6pt solid #1C6E47;padding:7pt 10pt 7pt;display:grid;grid-template-columns:29pt 1fr;align-content:center}
.c>b{font-family:Bodoni;font-weight:500;font-size:19pt;line-height:1;color:#1C6E47}
.c h3{font-family:Bodoni;font-weight:600;font-size:10pt;line-height:1.2;letter-spacing:.02em;text-transform:uppercase;color:#183828}
.c p{margin-top:3pt}.c .ref{font-weight:700;font-size:6.6pt;letter-spacing:.14em;text-transform:uppercase;color:#1C6E47;margin-top:3pt}
.ps{background:#F5F5F1;padding:10pt 13pt}.ps.two{columns:2;column-gap:20pt}.ps p{margin-bottom:3.5pt;padding-left:15pt;text-indent:-15pt;break-inside:avoid}
.ps sup{display:inline-block;width:15pt;text-indent:0;font-size:6.5pt;font-weight:700;color:#1C6E47}
.q{border-left:2.4pt solid #1C6E47;background:#F5F5F1;padding:9pt 12pt;font-size:10pt}
.lines{flex:1;min-height:.35in;overflow:hidden}.lines i{display:block;height:25pt;border-bottom:.7pt solid #aebdb4}
.foot{display:flex;justify-content:space-between;font-size:6.8pt;color:#3D4A42;margin-top:10pt}
""")

def plain(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", s))).strip()

def esc(s):
    s = re.sub(r'(^|[\s(])"', r'\1“', s).replace('"', "”").replace("'", "’")
    return H.escape(s)

def dark_logo():
    """The site logo has white lettering for dark headers; print it in dark green."""
    import io
    from PIL import Image
    im = Image.open(os.path.join(ROOT, "assets/img/logo.png")).convert("RGBA")
    im.putdata([(24, 56, 40, a) if min(r, g, b) > 170 else (r, g, b, a) for r, g, b, a in im.getdata()])
    f = io.BytesIO(); im.save(f, "PNG")
    return "data:image/png;base64," + base64.b64encode(f.getvalue()).decode()

LOGO = dark_logo()

def page(eb, title, sub, big_label, big, inner, fs="8.3pt", bigsize="14pt", name=None):
    nm = '<div class="name"><span class="eb">%s</span><i></i></div>' % esc(name) if name else ""
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><title>%s</title><style>:root{--fs:%s;--big:%s}%s</style><body><div class="page">'
            '<div class="top"><div><div class="eb">GateCity Buckhead &middot; %s</div><h1>%s</h1><div class="sub">%s</div></div><img src="%s" alt="GateCity Buckhead"></div>'
            '<div class="big"><div class="eb">%s</div><p>%s</p></div>%s%s'
            '<div class="foot"><span>GateCity Buckhead &middot; Sundays at 11am &middot; Atlanta International School &middot; gatecitybuckhead.com</span><span>Scripture: World English Bible (WEB)</span></div></div></body></html>'
            % (esc(title), fs, bigsize, CSS, esc(eb), esc(title), esc(sub), LOGO, esc(big_label), esc(big), nm, inner))

def cards(items, one=False):
    return '<div class="grid%s">%s</div>' % (" one" if one else "", "".join(
        '<div class="c"><b>%d</b><div><h3>%s</h3><p>%s</p>%s</div></div>' % (i, esc(t), esc(x), '<div class="ref">%s</div>' % esc(r) if r else "")
        for i, (t, x, r) in enumerate(items, 1)))

# slug -> (title, subtitle, name line)
POSTS = {
 "how-to-pray-for-your-daughter": ("Prayers for My Daughter", "10 prayers from Scripture", "My daughter’s name"),
 "how-to-pray-for-your-son": ("Prayers for My Son", "10 prayers from Scripture", "My son’s name"),
 "how-to-pray-for-your-family": ("Prayers for My Family", "10 prayers for your home", "Our family"),
 "how-to-pray-for-your-husband": ("Prayers for My Husband", "10 prayers from Scripture", "My husband’s name"),
 "how-to-pray-for-your-wife": ("Prayers for My Wife", "10 prayers from Scripture", "My wife’s name"),
 "how-to-pray-for-your-church": ("Prayers for My Church", "8 prayers for your pastors and people", "My church and pastors"),
 "how-to-pray-for-your-legacy": ("Prayers for My Legacy", "Praying for your children’s children", "The names I am praying for"),
 "how-to-pray-for-a-prodigal-child": ("Prayers for a Prodigal", "Hope for parents waiting on a child to come home", "My child’s name"),
}

def post(slug):
    title, sub, name = POSTS[slug]
    src = open(os.path.join(ROOT, "posts", slug + ".html"), encoding="utf-8").read().split("---", 2)[2]
    if "<strong>Pray:</strong>" in src:
        items = []
        for m in re.finditer(r"<h3>\d+\. (.*?)</h3>(.*?)(?=<h3>|<h2>)", src, re.S):
            pr = plain(re.search(r"<strong>Pray:</strong>(.*?)</p>", m.group(2), re.S).group(1)).strip('"')
            refs = [plain(r).split(", World")[0] for r in re.findall(r"</em></p><p>(.*?)</p></blockquote>", m.group(2), re.S)]
            items.append((plain(m.group(1)), pr, " · ".join(refs)))
        big = plain(re.search(r"<h2>A Short Prayer.*?<p><em>(.*?)</em>", src, re.S).group(1))
        label = "A short prayer for today"
        size = "12pt"
    else:
        items = []
        for li in re.findall(r"<li><p>(.*?)</p></li>", src, re.S):
            m = re.match(r"<strong>(.*?)</strong>(.*)", li, re.S)
            t, x = plain(m.group(1)).rstrip("."), plain(m.group(2))
            if x.startswith(","):
                x = x[1:].strip(); x = x[0].upper() + x[1:]
            items.append((t, x, ""))
        big, label, size = plain(re.search(r"<strong>(.*?)</strong>", src, re.S).group(1)), "Start here", "14.5pt"
    want = int(re.match(r"\d+", sub).group(0)) if sub[0].isdigit() else 7
    assert len(items) == want, (slug, len(items))
    return page("Prayer Guide", title, sub, label, big, '<h2>Pray these over them</h2>'.replace("over them", {"how-to-pray-for-your-family": "over your home", "how-to-pray-for-your-church": "with your church", "how-to-pray-for-your-legacy": "over the generations"}.get(slug, "by name")) + cards(items, len(items) == 7),
                fs="8.3pt" if len(items) != 7 else "9.6pt", bigsize=size, name=name)

def worship():
    src = open(os.path.join(ROOT, "posts/what-is-worship.html"), encoding="utf-8").read()
    sec = src.split("<h3>How to Enter the Presence of God</h3>")[1].split("<h3>")[0]
    items = [(plain(t).rstrip("."), plain(x), "") for t, x in re.findall(r"<p><strong>\d\. (.*?)</strong>(.*?)</p>", sec, re.S)]
    assert len(items) == 5
    q = re.findall(r"<blockquote><p><em>(.*?)</em></p><p>(.*?)</p>", sec, re.S)
    items[3] = (items[3][0], plain(q[1][0]), "James 4:8")
    m = re.search(r"Take two minutes right now\. (.*?)</p>", src, re.S)
    return page("Worship Guide", "Enter His Presence", "Five steps for worship at home", "Psalm 100:4", plain(q[0][0]),
                "<h2>How to enter the presence of God</h2>" + cards(items, True) + '<h2>Take two minutes right now</h2><div class="q">%s</div>' % esc(plain(m.group(1))), fs="9.8pt", bigsize="16pt")

def psalm(p, web):
    v = web[str(p["n"])]
    chars = sum(len(t) for _, t in v)
    two = len(v) > 5
    fs = "8.4pt" if chars > 1300 else "9.4pt"
    inner = ('<h2>Psalm %d</h2><div class="ps%s">%s</div><h2>A question to sit with</h2><div class="q">%s</div><div class="lines">%s</div>'
             '<h2>A prayer you can pray</h2><div class="big" style="margin-top:0"><p>%s</p></div>'
             % (p["n"], " two" if two else "", "".join("<p><sup>%s</sup>%s</p>" % (n, esc(t)) for n, t in v), esc(p["prompt"]), "<i></i>" * 14, esc(p["prayer"])))
    return page("Songs of Ascent", p["title"], "Psalm %d · A Song of Ascents" % p["n"], "The short answer", p["answer"], inner, fs=fs, bigsize="13pt")

def main():
    from playwright.sync_api import sync_playwright
    from psalms_data import PSALMS
    web = json.load(open(os.path.join(ROOT, "psalms_web.json"), encoding="utf-8"))
    docs = {s: post(s) for s in POSTS}
    docs["what-is-worship"] = worship()
    for p in PSALMS:
        docs["psalm-%d" % p["n"]] = psalm(p, web)
    only = sys.argv[2:]
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 816, "height": 1056})
        for slug, doc in docs.items():
            if only and slug not in only:
                continue
            pg.set_content(doc); pg.evaluate("document.fonts.ready")
            over = pg.evaluate("(()=>{const p=document.querySelector('.page');const L=document.querySelector('.lines');return [p.scrollHeight-p.clientHeight, L?L.clientHeight:null, [...document.querySelectorAll('.c')].some(c=>c.scrollHeight>c.clientHeight+2)]})()")
            pg.pdf(path=os.path.join(OUT, slug + "-printable.pdf"), width="8.5in", height="11in", print_background=True)
            print(slug, "overflow/lines/cards:", over)
        b.close()

main()

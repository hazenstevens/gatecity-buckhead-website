#!/usr/bin/env python3
"""7 Days of Prayer guide (PDF) and the seven daily emails, from prayer7_data.py.
Run: python3 tools/make_prayer7_pdf.py <folder with node_modules/@fontsource*>"""
import os, sys, html as H, io, base64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import prayer7_data as D
F = os.path.join(sys.argv[1], "node_modules")
b = lambda p: base64.b64encode(open(p, "rb").read()).decode()
def face(n, p, w, s="normal"): return "@font-face{font-family:'%s';font-weight:%s;font-style:%s;src:url(data:font/woff2;base64,%s)}" % (n, w, s, b(os.path.join(F, p)))
def q(s): return H.escape(s.replace("'", "’"))
from PIL import Image
im = Image.open(os.path.join(ROOT, "assets/img/logo.png")).convert("RGBA")
im.putdata([(24, 56, 40, a) if min(r, g, bb) > 170 else (r, g, bb, a) for r, g, bb, a in im.getdata()])
f = io.BytesIO(); im.save(f, "PNG"); LOGO = "data:image/png;base64," + base64.b64encode(f.getvalue()).decode()
WL = "data:image/png;base64," + b(os.path.join(ROOT, "assets/img/logo.png"))
CSS = face("Bodoni", "@fontsource-variable/bodoni-moda/files/bodoni-moda-latin-wght-normal.woff2", "400 900") + face("Cormorant", "@fontsource/cormorant-garamond/files/cormorant-garamond-latin-500-italic.woff2", 500, "italic") + """
@page{size:letter;margin:0}*{box-sizing:border-box;margin:0;padding:0}html{-webkit-print-color-adjust:exact}
body{font-family:Montserrat;color:#0E1A13;font-weight:500}
.p{width:8.5in;height:11in;overflow:hidden;background:#F6F1E6;padding:.7in .8in .5in;display:flex;flex-direction:column;page-break-after:always;position:relative}
.eb{font-weight:700;font-size:8.5pt;letter-spacing:.2em;text-transform:uppercase;color:#1C6E47}
h1,h2{font-family:Bodoni;font-weight:600;text-transform:uppercase;letter-spacing:.02em;color:#183828;line-height:1.08}
.cover{background:#183828;color:#F6F1E6;justify-content:space-between;padding:.9in .85in .8in}.cover h1{color:#F6F1E6;font-size:50pt}.cover .eb{color:#8fd3b1}
.cover .l{font-family:Cormorant;font-style:italic;font-size:23pt;line-height:1.25;margin-top:20pt}.cover img{width:2.2in}
.rule{height:2pt;width:1in;background:#8fd3b1;margin:22pt 0}
.top{display:flex;justify-content:space-between;align-items:center}.top img{width:1.35in}
.day{display:flex;align-items:center;gap:20pt;margin:26pt 0 20pt}.day b{font-family:Bodoni;font-weight:500;font-size:76pt;line-height:.8;color:#1C6E47}.day h2{font-size:28pt}
.re{font-size:11.5pt;line-height:1.62}
.v{background:#fff;border-top:2.4pt solid #1C6E47;padding:16pt 20pt;margin:22pt 0}.v p{font-family:Cormorant;font-style:italic;font-size:19pt;line-height:1.28;margin:6pt 0 8pt;color:#183828}
.ref{font-weight:700;font-size:9pt;color:#1C6E47}
.pr{border-left:3pt solid #1C6E47;padding:2pt 0 2pt 18pt}.pr p{font-size:11.5pt;line-height:1.62;margin-top:6pt}
.ln{flex:1;margin-top:18pt;overflow:hidden}.ln i{display:block;height:27pt;border-bottom:.8pt solid #b7c2b2}
.ft{display:flex;justify-content:space-between;font-size:7.5pt;color:#3D4A42;margin-top:14pt}
ol{list-style:none;margin-top:16pt}li{display:flex;gap:14pt;align-items:baseline;padding:5.5pt 0;border-bottom:.8pt solid #d3d2c0;font-size:12pt}li b{font-family:Bodoni;font-weight:500;font-size:19pt;color:#1C6E47;width:18pt}
.in p{font-size:11.5pt;line-height:1.62;margin-top:11pt}.in h2{font-size:28pt;margin-top:22pt}.in .v p{font-size:17pt;line-height:1.28}
"""
ft = '<div class="ft"><span>GateCity Buckhead &middot; gatecitybuckhead.com</span><span>Scripture: World English Bible (WEB)</span></div>'
top = '<div class="top"><span class="eb">7 Days of Prayer</span><img src="%s"></div>' % LOGO
P = ['<section class="p cover"><img src="%s"><div><div class="eb">A free prayer guide</div><div class="rule"></div><h1>7 Days of Prayer for Your Son or Daughter</h1><div class="l">%s</div></div><div class="eb">GateCity Buckhead &middot; Pastor Hazen Stevens</div></section>' % (WL, q(D.LINE)),
 '<section class="p in">%s<h2>Before you begin</h2><p>Thank you for praying for your child. I believe the prayers of a parent matter more than we can see right now.</p><p>For the next seven days, take five minutes. Read the short reflection. Read the Scripture out loud. Then pray the prayer, and put your child’s name wherever it says “my child.” If you have more than one, pray it again for each of them. There are lines on every page to write down what God brings to mind.</p><p>These prayers work for a newborn, a teenager or a grown son or daughter. It is never too early, and it is never too late.</p><p>Hazen</p><div class="eb" style="margin-top:26pt">Seven days, seven parts of their life</div><ol>%s</ol><div class="day" style="margin:22pt 0 0"><span class="eb" style="white-space:nowrap">I am praying for</span><i style="flex:1;border-bottom:.9pt solid #7d9186;height:14pt"></i></div><div style="flex:1"></div>%s</section>' % (top, "".join('<li><b>%d</b><span>%s</span></li>' % (d["n"], q(d["area"])) for d in D.DAYS), ft)]
for d in D.DAYS:
    P.append('<section class="p">%s<div class="day"><b>%d</b><div><div class="eb" style="margin-bottom:6pt">Day %d</div><h2>%s</h2></div></div><p class="re">%s</p><div class="v"><div class="eb">Scripture to read</div><p>%s</p><div class="ref">%s</div></div><div class="pr"><div class="eb">Pray over your child</div><p>%s</p></div><div class="ln">%s</div>%s</section>' % (top, d["n"], d["n"], q(d["title"]), q(d["reflect"]), q(d["verse"]), d["ref"], q(d["prayer"]), "<i></i>" * 8, ft))
P.append('<section class="p in">%s<h2>Keep praying</h2><p>You prayed for seven days. Don’t stop here. Start again at Day 1, or pick one part of your child’s life and pray for it all week.</p><p>Tell them, too. Let your son or daughter know you have been praying for them, and ask how you can pray this week. That one question can open a door.</p><div class="eb" style="margin-top:30pt">More to help you pray</div><ol><li><span><strong>How to Pray for My Son</strong><br>gatecitybuckhead.com/blog/how-to-pray-for-your-son</span></li><li><span><strong>How to Pray for My Daughter</strong><br>gatecitybuckhead.com/blog/how-to-pray-for-your-daughter</span></li><li><span><strong>How to Pray for a Prodigal Child</strong><br>gatecitybuckhead.com/blog/how-to-pray-for-a-prodigal-child</span></li><li><span><strong>Family Matters, a free 8-day Bible plan</strong><br>gatecitybuckhead.com/plans/family-matters</span></li></ol><div class="v"><div class="eb">Let us pray with you</div><p>Send our pastors a prayer request any time, or come worship with us on Sunday at 11am in Buckhead.</p><div class="ref">gatecitybuckhead.com &middot; 2890 N Fulton Dr NE, Atlanta</div></div><div style="flex:1"></div>%s</section>' % (top, ft))
os.makedirs(os.path.join(ROOT, "assets/pdf/prayers"), exist_ok=True)
out = os.path.join(ROOT, "assets/pdf/prayers/7-days-of-prayer-for-your-son-or-daughter.pdf")
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch(); g = br.new_page(); g.set_content('<html lang="en"><meta charset="utf-8"><title>%s</title><style>%s</style>%s</html>' % (D.TITLE, CSS, "".join(P))); g.evaluate("document.fonts.ready")
    print(g.evaluate("[...document.querySelectorAll('.p')].map(p=>[p.scrollHeight-p.clientHeight,(p.querySelector('.ln')||{}).clientHeight])"))
    g.pdf(path=out, width="8.5in", height="11in", print_background=True); br.close()

# --- emails -------------------------------------------------------------------
S = "https://gatecitybuckhead.com"; PDF = S + "/assets/pdf/prayers/7-days-of-prayer-for-your-son-or-daughter.pdf"
SANS = "font-family:Helvetica,Arial,sans-serif;"; SER = "font-family:Georgia,'Times New Roman',serif;"
EO = os.path.join(ROOT, "emails/prayer7"); os.makedirs(EO, exist_ok=True)
ASK = '<p style="margin:24px 0 0;padding:18px 0 0;border-top:1px solid #e3dfd0"><strong style="color:#183828">How can I pray for your children?</strong><br>Reply to this email with your prayer request. It comes to me, and I will pray for them.</p>'
for d in D.DAYS:
    nxt = next((x for x in D.DAYS if x["n"] == d["n"] + 1), None)
    intro = '<p style="margin:0 0 18px">I am so glad you are doing this. Each day for a week, I will send you a short reflection, a Scripture and a prayer for one part of your child&rsquo;s life. Put their name wherever it says &ldquo;my child.&rdquo;</p>' if d["n"] == 1 else ""
    if d["n"] == 1: close = '<p style="margin:24px 0 0">Tomorrow: %s.</p><p style="margin:14px 0 0">Want all seven days now? <a href="%s" style="color:#1C6E47;font-weight:bold">Download the full guide (PDF)</a>.</p>' % (nxt["area"].lower(), PDF)
    elif nxt: close = '<p style="margin:24px 0 0">Tomorrow: %s.</p>' % nxt["area"].lower()
    else: close = '<p style="margin:24px 0 0">You prayed for seven days. Tell your son or daughter you have been praying for them, and ask how you can pray this week.</p><p style="margin:22px 0 0"><a href="%s/plans/family-matters/" style="display:inline-block;background:#1C6E47;color:#ffffff;text-decoration:none;font-weight:bold;padding:14px 24px;border-radius:28px">Keep going: Family Matters, a free 8-day plan</a></p>' % S
    e = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="color-scheme" content="light only"><title>%s</title></head><body style="margin:0;background:#F6F1E6"><div style="display:none;max-height:0;overflow:hidden">%s</div>'
     '<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" bgcolor="#F6F1E6" style="background-color:#F6F1E6"><tr><td align="center" style="padding:20px 12px"><table role="presentation" width="600" cellpadding="0" cellspacing="0" bgcolor="#ffffff" style="width:100%%;max-width:600px;background-color:#ffffff">'
     '<tr><td bgcolor="#183828" style="background-color:#183828;padding:28px 32px"><img src="%s/assets/img/logo.png" width="150" alt="GateCity Buckhead" style="display:block;border:0"><p style="%smargin:22px 0 6px;font-size:12px;letter-spacing:2px;font-weight:bold;color:#8fd3b1">7 DAYS OF PRAYER &middot; DAY %d</p><h1 style="%smargin:0;font-size:30px;line-height:1.2;font-weight:normal;color:#F6F1E6">%s</h1></td></tr>'
     '<tr><td style="%sfont-size:16px;line-height:1.65;color:#0E1A13;padding:30px 32px">%s<p style="margin:0">%s</p>'
     '<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="margin:24px 0"><tr><td bgcolor="#F6F1E6" style="background-color:#F6F1E6;border-top:3px solid #1C6E47;padding:20px 22px"><p style="margin:0 0 8px;font-size:12px;letter-spacing:2px;font-weight:bold;color:#1C6E47">SCRIPTURE TO READ</p><p style="%smargin:0 0 8px;font-size:20px;line-height:1.45;font-style:italic;color:#183828">%s</p><p style="margin:0;font-size:14px;font-weight:bold;color:#1C6E47">%s (WEB)</p></td></tr></table>'
     '<p style="margin:0 0 6px;font-size:12px;letter-spacing:2px;font-weight:bold;color:#1C6E47">PRAY OVER YOUR CHILD</p><p style="margin:0">%s</p>%s%s<p style="margin:24px 0 0">Praying with you,<br>Hazen</p></td></tr>'
     '<tr><td style="%sfont-size:12px;line-height:1.6;color:#3D4A42;padding:20px 32px;border-top:1px solid #e3dfd0">You are getting this because you asked for 7 Days of Prayer at gatecitybuckhead.com.<br>GateCity Buckhead | 2890 N Fulton Dr NE, Atlanta, GA 30305<br><a href="{{UNSUB_URL}}" style="color:#1C6E47">Unsubscribe</a></td></tr></table></td></tr></table></body></html>'
     % (q(d["subject"]), q("A short reflection, a Scripture and a prayer for today."), S, SANS, d["n"], SER, q(d["title"]), SANS, intro, q(d["reflect"]), SER, q(d["verse"]), d["ref"], q(d["prayer"]), close, ASK, SANS))
    open(os.path.join(EO, "day-%d.html" % d["n"]), "w").write(e)

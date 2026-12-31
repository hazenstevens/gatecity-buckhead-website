#!/usr/bin/env python3
"""
Assembles the GateCity Buckhead site from partials/ + pages/ into plain HTML
at the repo root. No dependencies. Run:  python3 build.py

Edit content in pages/ and partials/ -- never the generated .html at the root,
those get overwritten. Every outbound URL lives in LINKS below, so a changed
Zoom link or Church Center form is a one-line edit here.
"""
import os, re, datetime, shutil, hashlib, html as _html

ROOT = os.path.dirname(os.path.abspath(__file__))

# --- Every outbound link, in one place ------------------------------------
BASE = "https://gatecitybuckhead.com"   # canonical site URL (Netlify primary domain)
CC = "https://gatecity-buckhead.churchcenter.com"

LINKS = {
    "GIVE":            CC + "/giving",
    "GIVE_GENERAL":    CC + "/giving/to/general-tithes-offering",
    "GIVE_99":         CC + "/giving/to/99-for-the-1",
    "GIVE_MISSIONS":   CC + "/giving/to/missions",
    "GIVE_BENEV":      CC + "/giving/to/benevolence",
    "GIVE_PRAYER":     CC + "/giving/to/building-fund",   # PCO fund slug (still "building-fund" until renamed in Planning Center)
    "FORM_VISIT":      CC + "/people/forms/888536",
    "FORM_SERVE":      CC + "/people/forms/856748",
    "FORM_CONNECT":    CC + "/people/forms/854046",   # "I Want To Learn More!" form
    "FORM_PRAYER":     CC + "/people/forms/912170",   # "Virtual Prayer" form
    "FORM_FORMATION":  CC + "/people/forms/1331359",
    "FORM_MEMBER":     CC + "/people/forms/858540",
    "FORM_BAPTISM":    CC + "/people/forms/888611",
    "FORM_KIDS":       CC + "/people/forms/888536",
    "FORM_KIDS_SN":    CC + "/people/forms/1076599",
    "FORM_COHORT":     CC + "/people/forms/1114259",
    "FORM_NEWSLETTER": CC + "/people/forms/920146",
    "ZOOM_PRAYER":     "https://us02web.zoom.us/j/83273443236?pwd=nOpbkxVsb64EkVEeYX81XsgnFiZDPH.1",   # passcode 212 embedded
    "ZOOM_FORUM":      "https://us02web.zoom.us/j/89552182099?pwd=NZStXMlLrbSG5Vkuh5JnjEC2QmKRXd.1",
    "ZOOM_FORMATION":  "https://us02web.zoom.us/j/83897703242?pwd=nenTjKEiuIJuAlJEhZNLKg3zgoW5Gv.1",
    "YT":              "https://www.youtube.com/@GateCityBuckhead",
    "POD_SPOTIFY":     "https://open.spotify.com/show/1vmVEsCNhoT7lfYynqWhnm",
    "POD_APPLE":       "https://podcasts.apple.com/us/podcast/gatecity-buckhead/id1797576803",
    "POD_YOUTUBE":     "https://www.youtube.com/playlist?list=PLZe6ANQOBlot8XAn-yYmKIyASu4-dkc86",
    "BLOG_SUBSCRIBE":  CC + "/people/forms/920146",   # TODO: swap for Mailchimp signup once decided
    "MAPS":            "https://maps.google.com/?q=2890+N+Fulton+Dr+NE,+Atlanta,+GA+30305",
    "PCL":             "https://presencecenteredlife.com/",
    "BIBLE_PLANS":     "https://www.bible.com/organizations/9853fe56-6a51-48d4-b050-a3b562cdb22d",
    "AMZ_MYSTERY":     "https://www.amazon.com/dp/B0HMZ9XFKX",  # Mystery & Majesty, Christmas devotional (Nov 2026)
    "AMZ_DETOX":       "https://www.amazon.com/dp/B0H8GDKBY4",
    "AMZ_MANIFEST":    "https://www.amazon.com/dp/B0H4S8Z9S8",
    "AMZ_STRONG":      "https://www.amazon.com/dp/B0GM97RPG1",
    "AMZ_BLESSED":     "https://www.amazon.com/dp/B0G2FGMHMB",
    "AMZ_CONVERSATIONS": "https://www.amazon.com/dp/B0F8J7F553",
    "AMZ_TRANSFORMED": "https://www.amazon.com/dp/B0DZCRD4C2",
    "AMZ_SEVEN_SEEDS": "https://www.amazon.com/dp/B0DX5244NC",
    "AMZ_LEGACY":      "https://www.amazon.com/dp/B0FMLMGGCN",
    "AMZ_KOC":         "https://www.amazon.com/dp/0802424899",
    "YV_KOC":          "https://my.bible.com/reading-plans/31471-know-own-change-journeying-towards-gods-heart-for",
    "OG_IMAGE":        BASE + "/assets/img/hero.jpg",  # link-preview image; must be absolute
}

# --- Newsletter signup ------------------------------------------------------
# Paste the Mailchimp embedded-form action URL here, e.g.
#   "https://gatecityatl.us21.list-manage.com/subscribe/post?u=XXXX&id=YYYY"
# While it's empty the forms fall back to Netlify Forms (submissions show up
# in Netlify -> Forms, and can email-notify), so nothing is ever lost.
MAILCHIMP_ACTION = "https://gatecitybuckhead.us3.list-manage.com/subscribe/post?u=b941189c6bb50530d38f746fd&id=cdb1521460&f_id=00e92be2f0"
MAILCHIMP_TAGS = "10814202,10812749"   # Mailchimp tag ids applied to website sign-ups: Website + GCB Weekly
# Extra tags a specific form can add, by name: {{NL_FORM:some-id:brief}}
MAILCHIMP_EXTRA_TAGS = {
    "brief": "10812754",   # "Parent Newsletter" = the BuckCity Brief (Kids page form)
}


def newsletter_form(form_id, extra=None):
    tpl = read("partials/newsletter-form.html")
    if MAILCHIMP_ACTION:
        u = re.search(r"[?&]u=([^&]+)", MAILCHIMP_ACTION)
        i = re.search(r"[?&]id=([^&]+)", MAILCHIMP_ACTION)
        honeypot = ""
        if u and i:
            honeypot = '<div style="position:absolute;left:-5000px" aria-hidden="true"><input type="text" name="b_%s_%s" tabindex="-1" value=""></div>' % (u.group(1), i.group(1))
        tag_ids = MAILCHIMP_TAGS
        if extra:
            tag_ids = ",".join(t for t in [MAILCHIMP_TAGS, MAILCHIMP_EXTRA_TAGS[extra]] if t)
        tags = ('<input type="hidden" name="tags" value="%s">' % tag_ids) if tag_ids else ""
        vals = {"NL_ACTION": MAILCHIMP_ACTION, "NL_ATTRS": ' target="_blank"', "NL_HIDDEN": tags + honeypot}
    else:
        vals = {"NL_ACTION": "/thanks", "NL_ATTRS": ' name="newsletter" data-netlify="true" netlify-honeypot="website"',
                "NL_HIDDEN": '<input type="hidden" name="form-name" value="newsletter"><p class="sr-only" aria-hidden="true"><label>Leave this empty <input name="website" tabindex="-1" autocomplete="off"></label></p>'}
    vals["NL_ID"] = form_id
    for k, v in vals.items():
        tpl = tpl.replace("{{%s}}" % k, v)
    return tpl


# --- 99 for the 1 progress -------------------------------------------------
# Update this number when a new partner joins (individual or church), then
# rebuild. It drives the progress bars on /pledge and /99-for-the-1.
DONORS_99 = 1


# --- Images. All local now (nothing depends on Squarespace). -------------
IMAGES = {
    "LOGO":   "/assets/img/logo.png",
    "HERO":   "/assets/img/hero.jpg",          # Easter 2026, 417A6646 (Eden)
    "HERO_M": "/assets/img/hero-1400.jpg",     # same, mobile size
    "AIS":    "/assets/img/ais.jpg",
    "PEOPLE": "/assets/img/people.jpg",        # Easter 2026, 417A6449 (Eden)
    "PRAYER": "/assets/img/worship.jpg",       # Easter 2026, 417A6831 (Eden)
    "WELCOME": "/assets/img/welcome.jpg",      # Easter 2026, 417A6310 (Eden) - greeter at the welcome table
    "GREETER": "/assets/img/greeter.jpg",      # Easter 2026, 417A6374 (Eden)
    "CHECKIN": "/assets/img/kids-checkin.jpg", # Easter 2026, 417A6353 (Eden) - BuckCity Kids check-in
    "HALLWAY": "/assets/img/hallway.jpg",      # Easter 2026, 417A6389 (Eden)
    "KIDS":   "/assets/img/kids.jpg",          # Easter 2026, 417A6307 (Eden) - parent + toddler
    "FORUM":  "/assets/img/sunday-forum.jpg",
    "TEAM":   "/assets/img/team.jpg",
    "T_HAZEN":    "/assets/img/team/hazen.jpg",
    "T_HANNAH":   "/assets/img/team/hannah.jpg",
    "T_SON":      "/assets/img/team/son.jpg",
    "T_ANDREW":   "/assets/img/team/andrew.jpg",
    "T_HALIMA":   "/assets/img/team/halima.jpg",
    "T_KARISSA":  "/assets/img/team/karissa.jpg",
    "T_KENNAH":   "/assets/img/team/kennah.jpg",
    "T_SARAH":    "/assets/img/team/sarah.jpg",
    "T_ANGEL":    "/assets/img/team/angel.jpg",
}

# Google tag. Paste the IDs from Google Analytics (G-...) and Google Ads (AW-...).
# Leave blank and nothing is added to the pages.
GA4_ID = "G-4MC8WLF9HS"   # Google Analytics 4 (property gatecitybuckhead.com, created Nov 9, 2026)
ADS_ID = "AW-18553804873"   # Google Ads (Ad Grant account 775-246-8219)
# Google Ads conversions: page slug -> conversion label. The thank-you page each
# form lands on fires its conversion (counted once per ad click).
ADS_CONVERSIONS = {
    "visit-thanks":   "d_47CJmMzbEdEMmwko9F",   # Plan a Visit form
    "webinar-thanks": "bQGJCO7KzbEdEMmwko9F",   # Your Walk with Jesus Webinar registration
    "prayer7-thanks": "SsYGCOeizbEdEMmwko9F",   # 7 Days of Prayer signup (counts as Email signup)
    "thanks":         "SsYGCOeizbEdEMmwko9F",   # Email signup (GCB Weekly)
    "christmas-thanks": "MH_aCKPD4bsdEMmwko9F",   # Christmas Eve registration (Nov 19, 2026)
    "gifts-thanks":   "2845CIDkn70dEMmwko9F",   # Spiritual Gifts Assessment full results requested (Nov 22, 2026)
    "wwj-thanks":     "-fBfCNHOpL0dEMmwko9F",   # Walk with Jesus Assessment full results requested (moved here Dec 20, 2026)
}


# Walk with Jesus Assessment finished (Nov 22, 2026): no thank-you page, the results
# screen is the thanks state. pages/assessment.html fires GA4 walk_assessment_complete and
# this Google Ads conversion ("Walk with Jesus Assessment (walk_assessment_complete)").
ASSESS_CONV_LABEL = "-fBfCNHOpL0dEMmwko9F"

# Google Analytics key events fired on each thank-you page (Nov 16, 2026), so form
# completions show in GA4 as well as in Google Ads.
GA4_PAGE_EVENTS = {
    "visit-thanks":     "plan_a_visit",
    "webinar-thanks":   "webinar_registration",
    "prayer7-thanks":   "email_signup",
    "thanks":           "email_signup",
    "christmas-thanks": "christmas_eve_registration",
    "gifts-thanks":     "gifts_assessment_complete",   # Spiritual Gifts Assessment: full results requested (Nov 22, 2026)
    "wwj-thanks":       "walk_assessment_complete",    # Walk with Jesus Assessment: full results requested (Dec 20, 2026)
}


def ga4_page_event(slug):
    name = GA4_PAGE_EVENTS.get(slug)
    if not (GA4_ID and name):
        return ""
    return ("\n<script>if(window.gtag)gtag('event','%s',{page_path:location.pathname});</script>" % name)


# Meta Pixel ("Gatecity Pixel", GateCity Buckhead business portfolio), Nov 19, 2026.
# Only on the Christmas Eve pages for now: PageView on both, CompleteRegistration on
# the thank-you page, so Meta can retarget visitors and count sign-ups.
META_PIXEL_ID = "593070213231082"
META_PIXEL_PAGES = {"christmas-eve": None, "christmas-thanks": "CompleteRegistration"}


def meta_pixel(slug):
    if not META_PIXEL_ID or slug not in META_PIXEL_PAGES:
        return ""
    ev = META_PIXEL_PAGES[slug]
    extra = ("fbq('track','%s',{content_name:'Christmas Eve 2026'});" % ev) if ev else ""
    return ("\n<script>!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?"
            "n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;"
            "n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];"
            "s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');"
            "fbq('init','%s');fbq('track','PageView');%s</script>"
            "<noscript><img height=\"1\" width=\"1\" style=\"display:none\" alt=\"\" "
            "src=\"https://www.facebook.com/tr?id=%s&ev=PageView&noscript=1\"></noscript>" % (META_PIXEL_ID, extra, META_PIXEL_ID))


def ads_conversion(slug):
    label = ADS_CONVERSIONS.get(slug)
    if not (ADS_ID and label):
        return ""
    # Enhanced conversions: the form stashes the visitor's contact info in sessionStorage
    # (key gcb-ec) right before redirecting here; gtag hashes it before sending to Google.
    return ("\n<script>(function(){var u=null;try{u=JSON.parse(sessionStorage.getItem('gcb-ec')||'null');sessionStorage.removeItem('gcb-ec');}catch(e){}"
            "if(u&&u.email){var d={email:String(u.email).trim().toLowerCase()};"
            "var p=String(u.phone||'').replace(/\\D/g,'');if(p.length===10)p='1'+p;if(p.length===11)d.phone_number='+'+p;"
            "if(u.first||u.last)d.address={first_name:String(u.first||'').trim().toLowerCase(),last_name:String(u.last||'').trim().toLowerCase()};"
            "gtag('set','user_data',d);}"
            "gtag('event','conversion',{send_to:'%s/%s',value:1.0,currency:'USD'});})();</script>"
            % (ADS_ID, label))

# Key events for Google Analytics (imported into Google Ads as conversions):
# a click to a YouVersion Bible plan (bible.com/reading-plans links only, Nov 22, 2026) = bible_plan_click, a click to buy a book = book_click,
# playing a message video = video_play, a devotional PDF = devotional_download (Nov 13, 2026).
# The prayer form fires prayer_request on a successful submit (assets/site.js).
# Dec 31, 2026: a click on a Google or Apple Maps link = get_directions; a click to a Church Center form
# (kids pre-register, connect, serve, membership, baptism) = connect_click.
CLICK_EVENTS = ("document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href]');if(!a)return;"
    "var h=a.href||'';var n=/bible\\.com\\/([a-z]{2,3}(-[a-z]{2,4})?\\/)?reading-plans\\//i.test(h)?'bible_plan_click':(/amazon\\.|amzn\\.to|a\\.co\\//i.test(h)?'book_click':"
    "(a.hasAttribute('data-yt-embed')||/youtube\\.com\\/watch|youtu\\.be\\//i.test(h)?'video_play':(/\\.pdf(\\?|#|$)/i.test(h)?'devotional_download':"
    "(/maps\\.google\\.|google\\.[a-z.]+\\/maps|maps\\.app\\.goo\\.gl|maps\\.apple\\.com/i.test(h)?'get_directions':"
    "(/churchcenter\\.com\\/people\\/forms\\//i.test(h)?'connect_click':'')))));"
    "if(n)gtag('event',n,{link_url:h,page_path:location.pathname});},true);")

def gtag():
    ids = [i for i in (GA4_ID, ADS_ID) if i]
    if not ids:
        return ""
    cfg = "".join("gtag('config','%s');" % i for i in ids)
    return ('<script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script>\n'
            '<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}'
            "gtag('js',new Date());%s" % (ids[0], cfg) + CLICK_EVENTS + "</script>")

SCHEMA = """<script type="application/ld+json">{"@context": "https://schema.org", "@type": "Church", "name": "GateCity Buckhead", "alternateName": "All Peoples Church, Inc.", "url": "https://gatecitybuckhead.com/", "telephone": "+1-404-419-7476", "image": "https://gatecitybuckhead.com/assets/img/hero.jpg", "logo": "https://gatecitybuckhead.com/assets/img/icon-512.png", "description": "A non-denominational, Spirit-filled, multi-ethnic church in Buckhead, Atlanta. Sundays at 11am at Atlanta International School, with BuckCity Kids for age 3 through 5th grade.", "address": {"@type": "PostalAddress", "streetAddress": "2890 N Fulton Dr NE", "addressLocality": "Atlanta", "addressRegion": "GA", "postalCode": "30305", "addressCountry": "US"}, "geo": {"@type": "GeoCoordinates", "latitude": 33.833876, "longitude": -84.3785181}, "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": "Sunday", "opens": "10:15", "closes": "13:30"}], "hasMap": "https://www.google.com/maps/place/?q=place_id:ChIJOT2M3r0P9YgRZCO6U3aUlPM", "parentOrganization": {"@type": "Organization", "name": "All Peoples Church, Inc."}, "sameAs": ["https://www.instagram.com/gcbuckhead/", "https://www.facebook.com/gatecitybuckhead", "https://www.youtube.com/@GateCityBuckhead"]}</script>"""  # one merged Church block (Dec 17 2026); hours match Google listing

# per-page link-preview image (path from site root); pages not listed use LINKS["OG_IMAGE"]
PAGE_OG = {
    "potluck": "/assets/img/potluck/potluck-card-v2.jpg",
    "cfk-printables": "/assets/cfk/cfk-share.jpg",  # Halima 11/21: own preview, not the main-page hero
}
NOINDEX = ("404", "potluck", "prayer7-thanks", "next-step", "cfk-printables-holiday", "thanks", "visit-thanks", "webinar-thanks", "christmas-thanks", "gifts-thanks", "wwj-thanks")  # christmas-eve, cohort, assessment: public as of Nov 3 2026

# Vision (5-4-3-2-1) video on /our-mission. Paste the YouTube video ID
# (the part after watch?v=). Blank = the video section is hidden.
VISION_VIDEO_YT = "YmUsydgXMBE"  # 90 Second DNA Video (unlisted)

def vision_video():
    if not VISION_VIDEO_YT:
        return ""
    return ('<section><div class="wrap"><div class="n99-video">'
            '<iframe src="https://www.youtube-nocookie.com/embed/%s" title="GateCity Buckhead vision: 5-4-3-2-1" '
            'style="width:100%%;height:100%%;border:0" allow="accelerometer; encrypted-media; picture-in-picture" allowfullscreen loading="lazy"></iframe>'
            '</div></div></section>' % VISION_VIDEO_YT)

# --- Spiritual Gifts Assessment (Nov 22, 2026). Content lives in gifts_data.py. ---
import gifts_data as GD


def gifts_json():
    import json
    return json.dumps({
        "parts": GD.PARTS,
        "partName": {p["id"]: p["name"] for p in GD.PARTS},
        "questions": [[q, g, t] for q, g, t in GD.QUESTIONS],
        "order": list(GD.GIFTS.keys()),
        "gifts": {k: {f: v[f] for f in ("name", "ref", "teaser", "family", "part")} for k, v in GD.GIFTS.items()},
    }, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def gifts_function_data():
    # netlify/functions/gifts-results/data.mjs, generated so the function and page share one source.
    import json
    g = {k: {"name": v["name"], "kind": v["kind"], "with": v["with"]} for k, v in GD.GIFTS.items()}
    p = [{"id": x["id"], "name": x["name"]} for x in GD.PARTS]
    src = ("// Generated by build.py from gifts_data.py. Do not edit by hand.\n"
           "export const GIFTS = %s;\nexport const PARTS = %s;\n" % (json.dumps(g, indent=1), json.dumps(p)))
    with open(os.path.join(ROOT, "netlify", "functions", "gifts-results", "data.mjs"), "w", encoding="utf-8") as f:
        f.write(src)


def gifts_email():
    # emails/gifts-results.html: the Mailchimp results email (paste into the flow's email as custom code).
    import html as H
    E = lambda s: H.escape(s, quote=False)
    def profile(k):
        v = GD.GIFTS[k]
        part = {p["id"]: p for p in GD.PARTS}[v["part"]]
        li = lambda xs: "".join('<li style="margin:0 0 6px">%s</li>' % E(x) for x in xs)
        return ('<p style="margin:0 0 4px;font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#1C6E47">%s &middot; %s gift</p>'
                '<h2 style="margin:0 0 6px;font-family:Georgia,serif;font-size:26px;color:#183828">%s</h2>'
                '<p style="margin:0 0 14px;font-style:italic;color:#555">&ldquo;%s&rdquo; %s (WEB)</p>'
                '<h3 style="margin:16px 0 6px;font-size:16px;color:#183828">What it is</h3><p style="margin:0 0 10px">%s</p>'
                '<h3 style="margin:16px 0 6px;font-size:16px;color:#183828">How it shows up</h3><ul style="margin:0 0 10px 18px;padding:0">%s</ul>'
                '<h3 style="margin:16px 0 6px;font-size:16px;color:#183828">How to grow in it</h3><ul style="margin:0 0 10px 18px;padding:0">%s</ul>'
                '<h3 style="margin:16px 0 6px;font-size:16px;color:#183828">Serve with it at GateCity</h3><p style="margin:0 0 14px">%s</p>'
                '<p style="margin:0 0 4px"><a href="%s" style="display:inline-block;background:#2F9264;color:#ffffff;text-decoration:none;font-weight:700;padding:11px 18px;border-radius:999px">%s &rarr;</a></p>'
                % (E(part["name"]), v["kind"].capitalize(), E(v["name"]), E(v["verse"]), E(v["ref"]), E(v["what"]), li(v["shows"]), li(v["grow"]), E(v["serve"]), v["link"], E(v["link_text"])))
    def block(field):
        keys = list(GD.GIFTS)
        out = []
        for i, k in enumerate(keys):
            out.append(("*|IF:%s=%s|*" if i == 0 else "*|ELSEIF:%s=%s|*") % (field, k) + profile(k))
        return "".join(out) + "*|END:IF|*"
    card = '<tr><td style="background:#ffffff;border-radius:14px;padding:26px 26px 22px;border:1px solid #e3ddd2">%s</td></tr><tr><td style="height:16px"></td></tr>'
    body = (
        '<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Your Spiritual Gifts Results</title></head>'
        '<body style="margin:0;padding:0;background:#f4efe6">'
        '<span style="display:none;max-height:0;overflow:hidden">Your top two gifts: *|GIFT1N|* and *|GIFT2N|*.</span>'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4efe6"><tr><td align="center" style="padding:24px 12px">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;font-family:Helvetica,Arial,sans-serif;font-size:16px;line-height:1.55;color:#2b2b2b">'
        '<tr><td style="background:#183828;border-radius:14px;padding:24px 26px 30px;color:#ffffff">'
        '<img src="https://gatecitybuckhead.com/assets/img/logo.png" alt="GateCity Buckhead" width="140" style="display:block;width:140px;height:auto;margin:0 0 22px">'
        '<p style="margin:0 0 6px;font-size:12px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:#6FD0A0">Your Spiritual Gifts Results</p>'
        '<h1 style="margin:0 0 12px;font-family:Georgia,serif;font-size:28px;line-height:1.25;color:#ffffff">*|FNAME|*, your top two gifts are *|GIFT1N|* and *|GIFT2N|*.</h1>'
        '<p style="margin:0;color:#dfe9e3">Thank you for taking the Spiritual Gifts Assessment. Every gift is given by grace, for the good of others (1 Peter 4:10). Your results are a starting place, not a label. Bring them to God in prayer, step out to serve, and let your church family help confirm what God is stirring in you.</p>'
        '</td></tr><tr><td style="height:16px"></td></tr>'
        + card % block("GIFT1") + card % block("GIFT2")
        + card % ('<h2 style="margin:0 0 8px;font-family:Georgia,serif;font-size:22px;color:#183828">How your gifts work together</h2><p style="margin:0 0 12px">*|GSYN|*</p>'
                  '<p style="margin:0 0 6px;font-weight:700">Your strongest gift in each part</p><p style="margin:0;color:#555">*|GPARTS|*</p>')
        + card % ('<h2 style="margin:0 0 8px;font-family:Georgia,serif;font-size:22px;color:#183828">Your next steps</h2>'
                  '<ul style="margin:0 0 12px 18px;padding:0">'
                  '<li style="margin:0 0 8px"><strong>Pray this week:</strong> "Holy Spirit, what do You want to do or say through me today?" Then pay attention.</li>'
                  '<li style="margin:0 0 8px"><strong>Join a prayer meeting.</strong> It is a safe place to grow in the gifts. <a href="https://gatecitybuckhead.com/digital-community#prayer" style="color:#1C6E47">See the times</a>.</li>'
                  '<li style="margin:0 0 8px"><strong>Find a place to serve.</strong> <a href="https://gatecity-buckhead.churchcenter.com/people/forms/856748" style="color:#1C6E47">Tell us you want to serve</a> and we will help you find a fit.</li>'
                  '<li style="margin:0 0 8px"><strong>Keep learning.</strong> Read <a href="https://gatecitybuckhead.com/blog/9-gifts-of-the-holy-spirit" style="color:#1C6E47">The 9 Gifts of the Holy Spirit</a> and get the book <a href="https://www.amazon.com/dp/B0H4S8Z9S8" style="color:#1C6E47">Manifest</a>.</li>'
                  '<li style="margin:0 0 8px"><strong>Gifts of the Spirit seminar.</strong> We are planning one, and you will be among the first to hear about it.</li>'
                  '<li style="margin:0"><strong>Join us on a Sunday.</strong> 11am at Atlanta International School in Buckhead, or online. <a href="https://gatecitybuckhead.com/new-here/" style="color:#1C6E47">Plan your visit</a>.</li></ul>'
                  '<p style="margin:0">Grace and peace,<br>Pastor Hazen Stevens<br>GateCity Buckhead</p>')
        + '<tr><td style="padding:8px 10px 0;font-size:12.5px;color:#777;text-align:center">You received this because you took the Spiritual Gifts Assessment at gatecitybuckhead.com and asked for your results.<br>'
          '*|LIST:ADDRESSLINE|*<br><a href="*|UPDATE_PROFILE|*" style="color:#777">Update preferences</a> &middot; <a href="*|UNSUB|*" style="color:#777">Unsubscribe</a></td></tr>'
        '</table></td></tr></table></body></html>\n')
    os.makedirs(os.path.join(ROOT, "emails"), exist_ok=True)
    with open(os.path.join(ROOT, "emails", "gifts-results.html"), "w", encoding="utf-8") as f:
        f.write(body)


# Blog posts that lead to the Spiritual Gifts Assessment (Hazen, Nov 16: Holy Spirit posts lead
# to the gifts assessment as the next step). "top" posts also get the box right after the opening answer.
GIFTS_CTA_TOP = ("9-gifts-of-the-holy-spirit", "understanding-the-gifts-of-the-holy-spirit")
GIFTS_CTA_POSTS = GIFTS_CTA_TOP + ("the-towel-before-the-title-understanding-the-five-fold-ministry", "how-to-be-filled-with-the-holy-spirit",
    "is-the-holy-spirit-a-person", "does-the-holy-spirit-live-in-me", "the-baptism-of-water-and-fire", "do-you-want-the-fire",
    "what-is-speaking-in-tongues", "walking-in-the-holy-spirit-amp-producing-lovenbsp", "we-serve-from-sonship")


def gifts_cta_html(compact=False):
    if compact:
        return ('<aside class="mid-cta gifts-cta"><div class="eyebrow">Free Spiritual Gifts Assessment</div>'
                '<h3>What are your spiritual gifts?</h3><p>Take our free three-part spiritual gifts test from Romans 12, 1 Corinthians 12 and Ephesians 4. '
                'See your top two gifts in about 10 minutes, then get your full results by email.</p>'
                '<div class="btn-row"><a class="btn btn-primary" href="/spiritual-gifts-assessment/?utm_source=blog&amp;utm_medium=cta">Take the Free Assessment <span class="arrow">&rarr;</span></a></div></aside>\n')
    return ('<aside class="mid-cta gifts-cta"><div class="eyebrow">Your next step</div>'
            '<h3>Discover how God has gifted you.</h3><p>Our free Spiritual Gifts Assessment walks through all three of Paul\'s lists: Romans 12, 1 Corinthians 12 and Ephesians 4. '
            'In about 10 minutes you will see your top two gifts, and we will email you your full results, with how to grow in your gifts and serve with them.</p>'
            '<div class="btn-row"><a class="btn btn-primary" href="/spiritual-gifts-assessment/?utm_source=blog&amp;utm_medium=cta">Take the Free Assessment <span class="arrow">&rarr;</span></a></div></aside>\n')


def with_gifts_cta(p, body):
    # The compact gifts box now comes from next_step_html() (top of every Holy Spirit post);
    # the full box still closes the gifts posts.
    if p["slug"] not in GIFTS_CTA_POSTS:
        return body
    return body + "\n" + gifts_cta_html()


# --- Blog "Your next step" box (Nov 22, 2026) --------------------------------
# One box right after each post's opening paragraph, so ad visitors see a matching,
# tracked next step without scrolling. Picked in this order:
#   Holy Spirit shelf -> Spiritual Gifts Assessment (gifts_assessment_complete)
#   church / first-visit posts -> Plan a Visit (plan_a_visit)
#   kids posts -> Christ Formed Kids printables (devotional_download on the PDFs)
#   a plan that lists the post in plans_data.py "blogs" -> that plan in YouVersion (bible_plan_click)
#   family shelf -> Family Matters plan; word studies -> Where Does My Help Come From? plan
#   anything else -> email signup (email_signup)
NEXT_VISIT_POSTS = ("first-sunday-at-church", "what-is-a-non-denominational-church", "what-is-the-church", "a-phygital-reality-of-the-church")
NEXT_KIDS_POSTS = ("how-to-teach-kids-gratitude", "advent-with-kids")
NEXT_WORD_POSTS = ("what-does-selah-mean", "what-does-hallelujah-mean", "what-does-amen-mean", "what-does-hosanna-mean",
                   "selah-shalom-shabbat", "greek-words-in-the-bible", "hebrew-words-in-the-bible")
NEXT_SHELF_PLAN = {"family": "family-matters", "psalms": "where-does-my-help-come-from", "hard-seasons": "the-surrendered-mind"}


def _plan_box(pl, eyebrow="Your next step"):
    import html as H
    days = ("Free %d-day Bible plan" % pl["days"]) if pl.get("days") else "Free Bible plan"
    return ('<aside class="mid-cta next-step"><div class="eyebrow">%s &middot; %s</div>'
            '<h3>%s</h3><p>%s</p>'
            '<div class="btn-row"><a class="btn btn-primary" href="%s" target="_blank" rel="noopener">Start the Plan in the Bible App <span class="arrow">&rarr;</span></a></div></aside>\n'
            % (eyebrow, days, H.escape(pl["title"]), H.escape(pl["subtitle"] + ". " + pl["lede"].split(". ")[0].rstrip(".") + "."), pl["url"]))


# Printable prayer guides (Dec 23, 2026): one-page PDFs in the Sunday-notes layout, made by
# tools/make_prayer_pdfs.py. A click on any .pdf link fires devotional_download (a Google Ads conversion).
PRINTABLES = {
    "how-to-pray-for-your-daughter": ("Pray these 10 prayers over your daughter.", "Keep all ten Scripture prayers on one page, with a place to write her name. Put it on the fridge, in your Bible or by her bed."),
    "how-to-pray-for-your-son": ("Pray these 10 prayers over your son.", "Keep all ten Scripture prayers on one page, with a place to write his name. Put it on the fridge, in your Bible or by his bed."),
    "how-to-pray-for-your-family": ("Pray these 10 prayers over your home.", "Keep all ten prayers for your family on one page. Put it on the fridge and pray one together tonight."),
    "how-to-pray-for-your-husband": ("Pray these 10 prayers for your husband.", "Keep all ten prayers on one page you can tuck in your Bible and come back to."),
    "how-to-pray-for-your-wife": ("Pray these 10 prayers for your wife.", "Keep all ten prayers on one page you can tuck in your Bible and come back to."),
    "how-to-pray-for-your-church": ("Pray these 8 prayers for your church.", "Keep all eight prayers for your pastors and people on one page, for your own prayer time or your small group."),
    "how-to-pray-for-your-legacy": ("Pray for the generations after you.", "Keep all seven prayers on one page, with a place to write the names you are praying for."),
    "how-to-pray-for-a-prodigal-child": ("Keep praying. Take this page with you.", "All seven prayers for a child who is far from God, on one page, with a place to write their name."),
    "what-is-worship": ("Five steps for worship at home.", "Keep the five steps for entering God's presence on one page, for your own time with Him."),
}


def printable_href(slug):
    f = "assets/pdf/prayers/%s-printable.pdf" % slug
    assert os.path.exists(os.path.join(ROOT, f)), f
    return "/" + f


def printable_btn(slug, label, cls="btn-primary"):
    return ('<a class="btn %s" href="%s" target="_blank" rel="noopener">%s <span class="arrow">&darr;</span></a>' % (cls, printable_href(slug), label))


def printable_box(p):
    """Top-of-post box: the printable first, the matching Bible plan as the second button."""
    import re as _re
    slug = p["slug"]
    head, text = PRINTABLES[slug]
    plan = _re.search(r'<a class="btn btn-primary" (href="https://[^"]*bible\.com/[^"]*"[^>]*)>', matched_step_html(p))
    second = '<a class="btn btn-outline" %s>Start the Free Bible Plan <span class="arrow">&rarr;</span></a>' % plan.group(1) if plan else ""
    return ('<aside class="mid-cta next-step"><div class="eyebrow">Free printable &middot; One page</div><h3>%s</h3><p>%s</p>'
            '<div class="btn-row">%s%s</div></aside>\n' % (head, text, printable_btn(slug, "Download the Free PDF"), second))


PRAYER7_POSTS = {"how-to-pray-for-your-son": "son", "how-to-pray-for-your-daughter": "daughter"}


def prayer7_box(slug):
    """Link from the son and daughter posts to the 7 Days of Prayer signup page."""
    return ('<aside class="mid-cta next-step"><div class="eyebrow">Free &middot; Seven days</div><h3>7 Days of Prayer for Your Son or Daughter</h3>'
            '<p>Get a daily prayer over every part of your %s\'s life, delivered right to your inbox. Each day has a short reflection, a key Scripture and a prayer. Or download all seven days as a PDF.</p>'
            '<div class="btn-row"><a class="btn btn-primary" href="/7-days-of-prayer/">Start the 7 Days <span class="arrow">&rarr;</span></a></div></aside>\n' % PRAYER7_POSTS[slug])


def with_printable(p, body):
    """A second download button where the prayers end."""
    if p["slug"] not in PRINTABLES:
        return body
    row = '\n<div class="btn-row" style="margin:28px 0">%s</div>\n' % printable_btn(p["slug"], "Download These Prayers (PDF)" if p["slug"] != "what-is-worship" else "Download the Five Steps (PDF)")
    for mark, after in (("</ol>", True), ("<h2>Make It a Family Rhythm</h2>", False), ("<h3>Worship Is a Way of Life</h3>", False)):
        if body.count(mark) == 1:
            return body.replace(mark, mark + row if after else row + mark)
    raise AssertionError("no place for the printable button: " + p["slug"])


def next_step_html(p):
    return printable_box(p) if p["slug"] in PRINTABLES else matched_step_html(p)


def matched_step_html(p):
    from plans_data import PLANS
    slug = p["slug"]
    shelf = (BY_POST.get(slug) or {}).get("slug")
    byslug = {x["slug"]: x for x in PLANS}
    if shelf == "holy-spirit" or slug in GIFTS_CTA_POSTS:
        return gifts_cta_html(True)
    if slug in NEXT_VISIT_POSTS:
        return ('<aside class="mid-cta next-step"><div class="eyebrow">Your next step &middot; Sundays at 11am</div>'
                '<h3>Come visit GateCity Buckhead this Sunday.</h3>'
                '<p>We meet at 11am at Atlanta International School, 2890 N Fulton Dr NE in Buckhead. Tell us you are coming and we will save you a seat and meet you at the door. Kids are welcome.</p>'
                '<div class="btn-row"><a class="btn btn-primary" href="/new-here/#plan">Plan Your Visit <span class="arrow">&rarr;</span></a></div></aside>\n')
    if slug in NEXT_KIDS_POSTS:
        return ('<aside class="mid-cta next-step"><div class="eyebrow">Your next step &middot; Free printables</div>'
                '<h3>Get the free Holiday Series lessons for your kids.</h3>'
                '<p>Eight Sunday lessons for preschool through 5th grade on gratitude and Christ coming near, with weekly coloring pages, kids journals and a parent guide from Christ Formed Kids.</p>'
                '<div class="btn-row"><a class="btn btn-primary" href="/cfk-printables">Get the Free Printables <span class="arrow">&rarr;</span></a></div></aside>\n')
    for pl in PLANS:
        if slug in (pl.get("blogs") or []):
            return _plan_box(pl)
    if shelf in NEXT_SHELF_PLAN and NEXT_SHELF_PLAN[shelf] in byslug:
        return _plan_box(byslug[NEXT_SHELF_PLAN[shelf]])
    if slug in NEXT_WORD_POSTS:
        return _plan_box(byslug["where-does-my-help-come-from"])
    return ""   # fallback: the email signup moves up instead (see with_next_step)


def with_next_step(p, body):
    body = with_printable(p, body)
    box = next_step_html(p)
    i = body.find("</p>")
    if not box:
        # Fallback next step: the weekly blog email, moved up from mid-post.
        box = midpost_cta_html()
        p["_nl_top"] = True
    if i > 0:
        return body[:i + 4] + "\n" + box + body[i + 4:]
    return box + body


# page slug -> (output path, <title>, meta description, solid header?)
PAGES = {
    "index":             ("index.html",                    "GateCity Buckhead | Sundays at 11am in Buckhead, Atlanta", "A presence-centered church in Buckhead. We gather Sundays at 11am at Atlanta International School. Plan your first visit.", False),
    "new-here":          ("new-here/index.html",            "Church in Buckhead, Atlanta | Plan a Visit | GateCity Buckhead",        "Looking for a church near you in Buckhead? GateCity Buckhead is a non-denominational, Spirit-filled church. Sundays at 11am at 2890 N Fulton Dr NE, Atlanta. Kids welcome, free parking.", True),
    "our-mission":       ("our-mission.html",               "Our Mission | GateCity Buckhead",         "GateCity Buckhead helps you walk closely with Jesus today and for the rest of your life. Our vision map, 5-4-3-2-1: five behaviors, four spaces, three promises, two distinctives, one purpose.", True),
    "our-beliefs":       ("our-beliefs.html",               "Our Beliefs | GateCity Buckhead",         "What we believe: the fifteen statements of faith that shape GateCity Buckhead.", True),
    "our-team":          ("our-team.html",                  "Our Team | GateCity Buckhead",            "Meet the leadership team at GateCity Buckhead in Atlanta.", True),
    "buckcity-kids":     ("buckcity-kids.html",             "Kids & Youth | GateCity Buckhead",       "BuckCity Kids for age 3 through 5th grade every Sunday at 11am (check-in at 10:45am), plus middle and high school youth gatherings. Pre-register before your first visit.", True),
    "digital-community": ("digital-community.html",         "Digital Community | GateCity Buckhead",   "Virtual prayer, Sunday Forum, Formation Nights and the Discipleship Cohort — ways to belong between Sundays.", True),
    "connect": ("connect/index.html", "Stay Connected | GateCity Buckhead", "Join GateCity Buckhead on Discord and get the GCB Weekly email.", True),
    "resources":         ("resources/index.html",           "Resources | GateCity Buckhead",           "Podcast, books, YouVersion reading plans, music and more from GateCity Buckhead.", True),
    "location":          ("location.html",                  "Where We Meet | GateCity Buckhead",       "GateCity Buckhead meets at Atlanta International School, 2890 N Fulton Dr NE. Directions and parking.", True),
    "pledge":            ("pledge.html",                    "Give | GateCity Buckhead",                "Give to GateCity Buckhead — one-time or recurring, and become one of the 99 partners helping us reach the one.", False),
    "99-for-the-1":      ("99-for-the-1.html",              "99 for the 1 | GateCity Buckhead",        "Jesus left the 99 to go after the one. We're believing for 99 partners — 90 individuals and 9 churches — to sustain and expand GateCity Buckhead.", False),
    "cfk-printables":    ("cfk-printables.html", "The Best Gift: Holiday Series Kids Curriculum | Christ Formed Kids", "Eight Sunday lessons for preschool through 5th grade on gratitude and Christ coming near, with weekly coloring pages, kids journals and a parent guide. From Christ Formed Kids at GateCity Buckhead.", True),
    "cfk-printables-holiday": ("cfk-printables-holiday.html", "Holiday Series Printables | Christ Formed Kids", "Printable lessons and coloring pages for The Best Gift Holiday Series.", True),
    "privacy":           ("privacy.html",                   "Privacy Policy | GateCity Buckhead",      "How GateCity Buckhead handles information collected through this website and our tools.", True),
    "cohort":            ("cohort.html",                    "Digital Discipleship Cohort | GateCity Buckhead", "Walk with Jesus daily and grow closer to Him than ever before. An online discipleship cohort from GateCity Buckhead: community, prayer, and simple weekly rhythms. Next cohort starts January 10, 2027.", True),
    "spiritual-gifts-assessment": ("spiritual-gifts-assessment/index.html", "Free Spiritual Gifts Assessment: What Are My Spiritual Gifts? | GateCity Buckhead", "A free spiritual gifts test in three parts: Romans 12, 1 Corinthians 12 and Ephesians 4. See your top two gifts in about 10 minutes, then get your full results by email.", True),
    "gifts-thanks":      ("spiritual-gifts-assessment/thanks.html", "Your Spiritual Gifts Results Are on the Way | GateCity Buckhead", "Thanks for taking the GateCity Buckhead Spiritual Gifts Assessment.", True),
    "wwj-thanks":        ("assessment/thanks.html",        "Your Walk with Jesus Results Are on the Way | GateCity Buckhead", "Thanks for taking the GateCity Buckhead Walk with Jesus Assessment.", True),
    "assessment":        ("assessment/index.html",         "Your Walk with Jesus Assessment | GateCity Buckhead", "A free, private snapshot of where you are in your walk with Jesus, with personal growth recommendations.", True),
    "next-step":         ("next-step/index.html",           "You Finished the Plan | GateCity Buckhead", "You finished a GateCity Buckhead Bible plan. Take the next step with the free Walk with Jesus Assessment.", True),
    "webinar-thanks":    ("cohort/thanks.html",             "You're Registered | GateCity Buckhead",  "Thanks for registering for Your Walk with Jesus Webinar.", True),
    "events":            ("events/index.html",              "Events | GateCity Buckhead", "Upcoming events at GateCity Buckhead in Buckhead, Atlanta, including our Christmas Eve candlelight service.", True),
    "fearless":          ("fearless/index.html",            "Struggling With Anxiety? Free Fearless Devotionals | GateCity Buckhead", "Struggling with anxiety? Three free 7-day Christian devotionals for anxiety and fear, 21 short video devotionals, and a message on fearless living from Pastor Hazen Stevens of GateCity Buckhead.", True),
    "christmas-eve":     ("christmas-eve/index.html",       "Christmas Eve Candlelight Service in Atlanta | GateCity Buckhead", "Looking for a Christmas Eve service in Atlanta? Our candlelight service in Buckhead is Thursday, December 24 at 5pm at Atlanta International School, followed by Christmas cookies. Save your spot.", True),
    "mystery-and-majesty": ("mystery-and-majesty/index.html", "Mystery & Majesty: A Free Advent Devotional | GateCity Buckhead", "A free four-week Advent devotional with daily Advent Scripture readings from GateCity Buckhead. Get extra copies on Amazon, read along on YouVersion, and join us for Christmas Eve candlelight on December 24 at 5pm.", True),
    "potluck":           ("potluck/index.html",              "Church Family Potluck, January 9 | GateCity Buckhead", "Hazen and Hannah are opening their home for a church family potluck. Save a seat and bring a dish you love.", True),
    "christmas-thanks":  ("christmas-eve/thanks.html",      "You're All Set for Christmas Eve | GateCity Buckhead", "Thanks for saving your spot at the GateCity Buckhead Christmas Eve candlelight service.", True),
    "visit-thanks":      ("new-here/thanks.html",           "You're All Set | GateCity Buckhead",      "Thanks for planning your visit to GateCity Buckhead. See you Sunday at 11am.", True),
    "prayer7":           ("7-days-of-prayer/index.html", "7 Days of Prayer for Your Son or Daughter | GateCity Buckhead", "A daily prayer over every part of their lives. Seven days of short reflections, Scripture and prayers for your son or daughter, delivered right to your inbox or as a free PDF guide.", True),
    "prayer7-thanks":    ("7-days-of-prayer/thanks.html", "Your 7 Days of Prayer | GateCity Buckhead", "Your free prayer guide for your son or daughter.", True),
    "thanks":            ("thanks.html",                    "Thanks for Subscribing | GateCity Buckhead", "You're on the GCB Weekly list.", True),
    "404":               ("404.html",                       "Page Not Found | GateCity Buckhead",      "That page doesn't exist.", True),
}


def fill(text, extra=None):
    vals = {}
    vals.update(LINKS)
    vals.update(IMAGES)
    vals["YEAR"] = str(datetime.date.today().year)
    vals["GTAG"] = gtag()
    vals["SCHEMA"] = SCHEMA
    vals["VISION_VIDEO"] = vision_video()
    vals["MOST_READ"] = most_read_html()
    vals["GIFTS_DATA"] = gifts_json()
    vals["ASSESS_SEND_TO"] = ("%s/%s" % (ADS_ID, ASSESS_CONV_LABEL)) if (ADS_ID and ASSESS_CONV_LABEL) else ""
    vals.setdefault("ROBOTS", "")
    vals["DONORS_99"] = str(DONORS_99)
    vals["DONORS_99_PCT"] = str(round(min(DONORS_99, 99) / 99 * 100, 1))
    # Cache-busting: short content hash of site.css / site.js so browsers
    # pick up new styles immediately after a deploy.
    for name in ("site.css", "site.js"):
        with open(os.path.join(ROOT, "assets", name), "rb") as f:
            vals[name.upper().replace(".", "_") + "_V"] = hashlib.md5(f.read()).hexdigest()[:8]
    if extra:
        vals.update(extra)
    text = re.sub(r"\{\{NL_FORM:([a-z0-9-]+)(?::([a-z]+))?\}\}", lambda m: newsletter_form(m.group(1), m.group(2)), text)
    for _ in range(3):  # allow one level of nesting
        for k, v in vals.items():
            text = text.replace("{{%s}}" % k, v)
    return text


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


# --- Blog -----------------------------------------------------------------
# Posts live in posts/<slug>.html: a front-matter header (title/date/author/
# cover/description) between --- lines, then the post body as plain HTML.
# Each renders to blog/<slug>.html (served at /blog/<slug>, matching the old
# Squarespace URLs) plus blog/index.html and the "From the Blog" cards.

def load_posts():
    posts = []
    pdir = os.path.join(ROOT, "posts")
    for fn in sorted(os.listdir(pdir)):
        if not fn.endswith(".html"):
            continue
        raw = read("posts/" + fn)
        m = re.match(r"---\n(.*?)\n---\n(.*)$", raw, re.S)
        if not m:
            raise SystemExit("posts/%s: missing front matter" % fn)
        meta = {}
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
        meta["slug"] = fn[:-5]
        meta["body"] = m.group(2).strip()
        meta["draft"] = meta.get("draft", "").lower() in ("true", "yes", "1")
        posts.append(meta)
    posts = [p for p in posts if not p["draft"]]
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


def inpost_html(p):
    import html as H
    items = [x.strip() for x in (p.get("inpost") or "").split("|") if x.strip()]
    if not items:
        return ""
    return '<p class="in-this-post"><strong>In this post:</strong> %s</p>\n' % " &middot; ".join(H.escape(x) for x in items)


# Mid-post next step (Nov 19, 2026): an email sign-up for the weekly blog inside every
# post, so ad visitors who read and leave have one obvious action. The sign-up lands
# on /thanks, which fires the Email signup conversion.
def midpost_cta_html():
    return ('<aside class="mid-cta"><div class="eyebrow">The GateCity Buckhead Blog</div>'
            '<h3>Get our weekly blog post right in your inbox.</h3>'
            '<p>One new post each week from our pastors, plus what is happening at GateCity Buckhead.</p>'
            + newsletter_form("nl-mid") + '</aside>\n')


def _post_body(p):
    b = with_next_step(p, with_gifts_cta(p, p["body"]))
    # Son and daughter posts: the 7 Days of Prayer box sits right after the 10 prayers, in place of
    # the weekly blog box (Hazen, Dec 24, 2026). The blog signup is still at the bottom of the page.
    return b if p.get("_nl_top") else with_midpost_cta(b, prayer7_box(p["slug"]) if p["slug"] in PRAYER7_POSTS else None)


def with_midpost_cta(body, cta=None):
    import re as _re
    cta = cta or midpost_cta_html()
    h2 = [m.start() for m in _re.finditer(r"<h2[ >]", body)]
    if len(h2) >= 2:
        i = h2[1]
    else:
        ends = [m.end() for m in _re.finditer(r"</p>", body)]
        if len(ends) < 5:
            return body + cta
        i = ends[3]
    return body[:i] + cta + body[i:]


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime("%B %-d, %Y")


# "What others are reading": the blog posts that bring the most visitors from Google
# (Search Console clicks, Sep 17 to Dec 17, 2026). Refresh this list each quarter.
MOST_READ = [
    "how-to-pray-for-your-son",
    "9-gifts-of-the-holy-spirit",
    "how-to-pray-for-your-daughter",
    "what-is-a-non-denominational-church",
    "the-towel-before-the-title-understanding-the-five-fold-ministry",
    "greek-words-in-the-bible",
    "what-does-selah-mean",
    "what-does-hallelujah-mean",
]


def most_read_html(limit=8, heading="What others are reading."):
    posts = {p["slug"]: p for p in load_posts()}
    lis = []
    for n, slug in enumerate([s for s in MOST_READ if s in posts][:limit], 1):
        p = posts[slug]
        short = re.split(r"(?<=\?)\s|:", p["title"])[0]
        lis.append('<li><a href="/blog/%s"><span class="mr-n">%d</span><span class="mr-t">%s</span></a></li>'
                   % (slug, n, _html.escape(short)))
    return ('<section class="tight most-read"><div class="wrap"><div class="eyebrow">Most read</div>'
            '<h2>%s</h2><ol class="mr-list">%s</ol></div></section>' % (heading, "".join(lis)))


def post_card(p, heading="h3"):
    return (
        '<a class="card post-card" href="/blog/%s">'
        '<div class="card-img wide"><img src="%s" alt="" loading="lazy"></div>'
        '<div class="card-body"><div class="card-when">%s &middot; %s</div>'
        '<%s>%s</%s><p>%s</p>'
        '<span class="card-link">Read <span class="arrow">&rarr;</span></span></div></a>'
        % (p["slug"], p["cover"], nice_date(p["date"]), _html.escape(p["author"]),
           heading, _html.escape(p["title"]), heading, _html.escape(p.get("description", "")))
    )


def _collections():
    from collections_data import COLLECTIONS
    by_post = {}
    for c in COLLECTIONS:
        for s in c["posts"]:
            by_post[s] = c
    return COLLECTIONS, by_post


FEEDBACK_HTML = """
<section class="tight fb-wrap" id="respond">
  <div class="wrap narrow">
    <div class="fb-card" data-fb-page="{page}">
      <h3>How helpful was this?</h3>
      <div class="fb-scale" role="group" aria-label="How helpful was this?">
        <button type="button" data-r="1">1</button><button type="button" data-r="2">2</button><button type="button" data-r="3">3</button><button type="button" data-r="4">4</button><button type="button" data-r="5">5</button>
      </div>
      <div class="fb-ends"><span>Not really</span><span>Very helpful</span></div>
      <div class="fb-how" hidden>
        <label for="fb-note">How so? <span class="fb-opt">(optional)</span></label>
        <textarea id="fb-note" maxlength="2000" rows="3" placeholder="What helped, or what was missing?"></textarea>
        <button type="button" class="btn btn-primary btn-sm fb-send">Send</button>
      </div>
      <p class="fb-thanks" hidden>Thank you. This helps us know what to write next.</p>
    </div>
    <div class="fb-forms">
      <form class="fb-form" name="blog-question" method="post" data-netlify="true" netlify-honeypot="website">
        <input type="hidden" name="form-name" value="blog-question"><input type="hidden" name="page" value="{page}">
        <p class="fb-hp" aria-hidden="true"><label>Leave this empty <input name="website" tabindex="-1" autocomplete="off"></label></p>
        <h3>Ask a question privately</h3>
        <p class="fb-sub">Your question comes straight to our pastors. It is never posted.</p>
        <label>First name<input name="name" required maxlength="80" autocomplete="given-name"></label>
        <label>Email<input name="email" type="email" required maxlength="200" autocomplete="email"></label>
        <label>Your question<textarea name="question" required maxlength="3000" rows="4"></textarea></label>
        <button class="btn btn-outline btn-sm" type="submit">Send my question</button>
        <p class="fb-done" hidden>Thank you. We'll read it and get back to you.</p>
      </form>
      <form class="fb-form" name="blog-story" method="post" data-netlify="true" netlify-honeypot="website">
        <input type="hidden" name="form-name" value="blog-story"><input type="hidden" name="page" value="{page}">
        <p class="fb-hp" aria-hidden="true"><label>Leave this empty <input name="website" tabindex="-1" autocomplete="off"></label></p>
        <h3>Share your story</h3>
        <p class="fb-sub">How has God used this in your life?</p>
        <label>First name<input name="name" required maxlength="80" autocomplete="given-name"></label>
        <label>Email<input name="email" type="email" required maxlength="200" autocomplete="email"></label>
        <label>Your story<textarea name="story" required maxlength="5000" rows="4"></textarea></label>
        <label class="fb-check"><input type="checkbox" name="ok_to_share" value="yes"> It's OK to share my story on the website with my first name.</label>
        <button class="btn btn-outline btn-sm" type="submit">Share my story</button>
        <p class="fb-done" hidden>Thank you for sharing. We read every story.</p>
      </form>
    </div>
  </div>
</section>
"""


def render_blog(head, header, footer):
    global BY_POST, SLUGS
    posts = load_posts()
    COLLS, BY_POST = _collections()
    SLUGS = {p["slug"]: p for p in posts}
    for p in posts:
        if p["slug"] not in BY_POST:
            print("  WARNING: post not on any shelf: " + p["slug"])
    post_tpl = read("pages/_post.html")
    index_tpl = read("pages/_blog-index.html")
    outs = []
    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        nav = ""
        if older:
            nav += '<a class="post-nav-link" href="/blog/%s"><span>&larr; Older</span><strong>%s</strong></a>' % (older["slug"], _html.escape(older["title"]))
        if newer:
            nav += '<a class="post-nav-link next" href="/blog/%s"><span>Newer &rarr;</span><strong>%s</strong></a>' % (newer["slug"], _html.escape(newer["title"]))
        path = "/blog/" + p["slug"]
        extra = {
            "TITLE": p["title"] + " | GateCity Buckhead Blog",
            "DESC": p.get("description", ""),
            "PATH": path,
            "OG_IMAGE": BASE + p["cover"],
            "POST_TITLE": _html.escape(p["title"]),
            "POST_DATE": nice_date(p["date"]),
            "POST_ISO": p["date"],
            "POST_AUTHOR": _html.escape(p["author"]),
            "POST_COVER": p["cover"],
            "POST_BODY": inpost_html(p) + _post_body(p),
            "POST_NAV": nav,
        }
        c = BY_POST.get(p["slug"])
        extra["POST_SHELF"] = (' &middot; <a href="/blog/topics/%s/">%s</a>' % (c["slug"], _html.escape(c["name"]))) if c else ""
        rel = ""
        if c:
            same = [s for s in c["posts"] if s != p["slug"] and s in SLUGS][:3]
            if same:
                rel = ('<section class="tight related"><div class="wrap"><div class="eyebrow">More in %s</div>'
                       '<div class="cards">%s</div><div class="btn-row" style="margin-top:22px"><a class="btn btn-outline" href="/blog/topics/%s/">See the whole shelf <span class="arrow">&rarr;</span></a></div></div></section>'
                       % (_html.escape(c["name"]), "".join(post_card(SLUGS[s]) for s in same), c["slug"]))
        extra["POST_RELATED"] = rel
        extra["POST_FEEDBACK"] = FEEDBACK_HTML.replace("{page}", path)
        extra["POST_BYLINE"], extra["POST_AUTHOR_CARD"] = author_bits(p)
        extra["POST_BODY"] = extra["POST_BODY"] + "\n" + post_ld(p) + qa_ld(p)
        doc = (
            "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n%s</head>\n<body class=\"solid-header\">\n%s\n%s\n%s\n</body>\n</html>\n"
            % (fill(head, extra), fill(header), fill(post_tpl, extra), fill(footer))
        )
        dest = os.path.join(ROOT, "blog", p["slug"] + ".html")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(doc)
        outs.append(("blog/" + p["slug"] + ".html", p["date"]))
    # index
    cards = "\n".join(post_card(p) for p in posts)
    extra = {"TITLE": "Blog | GateCity Buckhead", "DESC": "Weekly teaching and reflections from the pastors and team at GateCity Buckhead.",
             "PATH": "/blog/", "BLOG_CARDS": cards, "BLOG_COUNT": str(len(posts)),
             "BLOG_SHELVES": "\n".join(
                 '<a class="shelf-tile" href="/blog/topics/%s/"><strong>%s</strong><span>%d posts</span></a>'
                 % (c["slug"], _html.escape(c["name"]), len([s for s in c["posts"] if s in SLUGS])) for c in COLLS)}
    doc = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n%s</head>\n<body class=\"solid-header\">\n%s\n%s\n%s\n</body>\n</html>\n"
        % (fill(head, extra), fill(header), fill(index_tpl, extra), fill(footer))
    )
    with open(os.path.join(ROOT, "blog", "index.html"), "w", encoding="utf-8") as f:
        f.write(doc)
    outs.append(("blog/", posts[0]["date"] if posts else datetime.date.today().isoformat()))
    # shelf pages: /blog/topics/<slug>/
    for c in COLLS:
        items = [SLUGS[s] for s in c["posts"] if s in SLUGS]
        others = "".join('<a class="shelf-tile small" href="/blog/topics/%s/"><strong>%s</strong></a>' % (o["slug"], _html.escape(o["name"]))
                         for o in COLLS if o["slug"] != c["slug"])
        links = "".join('<li><p><a href="%s"%s>%s</a></p></li>' % (h, ' target="_blank" rel="noopener"' if h.startswith("{{AMZ") else "", _html.escape(l)) for l, h in c["links"])
        body = (
            '<div class="pagehead"><div class="wrap">'
            '<div class="eyebrow on-dark"><a href="/blog/" style="color:inherit">Blog</a> &middot; Library</div>'
            '<h1>%s.</h1><p class="lede">%s</p></div></div>\n'
            '<section><div class="wrap"><div class="cards blog-grid">%s</div></div></section>\n'
            '<section class="tight wwj-band"><div class="wrap narrow prose"><div class="eyebrow">Go deeper</div><ul>%s</ul></div></section>\n'
            '<section class="tight"><div class="wrap"><div class="eyebrow">More shelves</div><div class="shelf-grid">%s</div></div></section>\n'
            % (_html.escape(c["name"]), _html.escape(c["blurb"]), "\n".join(post_card(x) for x in items), links, others)
        )
        cpath = "/blog/topics/%s/" % c["slug"]
        extra = {"TITLE": "%s | GateCity Buckhead Blog" % c["name"], "DESC": c["blurb"], "PATH": cpath}
        doc = (
            "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n%s</head>\n<body class=\"solid-header\">\n%s\n%s\n%s\n</body>\n</html>\n"
            % (fill(head, extra), fill(header), fill(body, extra), fill(footer))
        )
        dest = os.path.join(ROOT, "blog", "topics", c["slug"], "index.html")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(doc)
        outs.append(("blog/topics/%s/index.html" % c["slug"], max(x["date"] for x in items) if items else datetime.date.today().isoformat()))
    latest = "\n".join(post_card(p) for p in posts[:3])
    hero = ""
    if posts:
        p = posts[0]
        desc = p.get("description", "")
        if len(desc) > 220:
            desc = desc[:220].rsplit(" ", 1)[0].rstrip(",.;:") + "..."
        hero = (
            '<section class="blog-hero">\n  <div class="wrap split wide-left">\n'
            '    <a class="msg-thumb" href="/blog/%s"><img src="%s" alt="" loading="lazy"></a>\n'
            '    <div>\n      <div class="eyebrow">From the Blog &middot; %s</div>\n'
            '      <h2>%s</h2>\n      <p class="lede">%s</p>\n'
            '      <div class="btn-row"><a class="btn btn-primary" href="/blog/%s">Read the Post <span class="arrow">&rarr;</span></a>'
            '<a class="btn btn-outline" href="/blog/">All Posts</a></div>\n    </div>\n  </div>\n</section>'
            % (p["slug"], p["cover"], nice_date(p["date"]), _html.escape(p["title"]), _html.escape(desc), p["slug"])
        )
    return outs, latest, hero


# --- Bible plan landing pages (data in plans_data.py) ----------------------
CTA_DEEPER = """<section class="dark">
  <div class="wrap narrow" style="text-align:center">
    <div class="eyebrow on-dark">Your Next Step</div>
    <h2>Do you want to go deeper in your walk with Jesus?</h2>
    <p class="lede">Take the free Your Walk with Jesus Assessment. In about 10 minutes you get a private snapshot of where you are today and personal next steps for growing closer to Jesus.</p>
    <div class="btn-row" style="justify-content:center"><a class="btn btn-primary" href="/assessment/">Take the Free Assessment <span class="arrow">&rarr;</span></a></div>
  </div>
</section>
"""


# /plans/ hub first screen: one-tap YouVersion buttons (bible_plan_click), Nov 22, 2026.
HUB_STARTS = [
    ("where-does-my-help-come-from", "Where Does My Help Come From? (5 days)"),
    ("the-surrendered-mind", "The Surrendered Mind (21 days)"),
    ("family-matters", "Family Matters (8 days)"),
    ("whole-bible-in-100-days", "Whole Bible in 100 Days"),
]


def plan_pages():
    import html as H
    from plans_data import PLANS
    byslug = {p["slug"]: p for p in PLANS}
    pages = {}
    cards = []
    for pl in PLANS:
        days = ("%d days" % pl["days"]) if pl.get("days") else "Reading plan"
        pts = "".join("<li>%s</li>" % H.escape(x) for x in pl["points"])
        qs = pl.get("questions") or []
        qhtml = ('<section class="tight plan-questions"><div class="wrap"><div class="eyebrow">Questions this Bible plan answers</div><ul class="plan-points">%s</ul></div></section>\n\n' % "".join("<li>%s</li>" % H.escape(q) for q in qs)) if qs else ""
        body = f"""<div class="pagehead">
  <div class="wrap">
    <div class="eyebrow on-dark">Free Bible Plan &middot; {days}</div>
    <h1>{H.escape(pl['title'])}.</h1>
    <p class="lede">{H.escape(pl['subtitle'])}</p>
  </div>
</div>

{qhtml}<section>
  <div class="wrap split wide-left">
    <a class="msg-thumb" href="{pl['url']}" target="_blank" rel="noopener">
      <img src="/assets/img/plans/yv/{pl['id']}.jpg" alt="{H.escape(pl['title'])} Bible plan cover" style="opacity:1">
    </a>
    <div>
      <p class="lede">{H.escape(pl['lede'])}</p>
      <ul class="plan-points">{pts}</ul>
      <p style="color:var(--ink-soft)">{H.escape(pl['who'])}</p>
      <div class="btn-row"><a class="btn btn-primary" href="{pl['url']}" target="_blank" rel="noopener">Start the Plan in the Bible App <span class="arrow">&rarr;</span></a></div>
      <p style="color:var(--ink-soft);font-size:14px;margin-top:14px">Free in the Bible App by YouVersion, on your phone or computer.</p>
    </div>
  </div>
</section>

<!--EXTRA-->{{CTA_DEEPER}}"""
        se = pl.get("series")
        extra_html = ""
        from series_data import SERIES as _S
        _ss = next((x for x in _S if pl["slug"] in ([x["plan"]] if isinstance(x.get("plan"), str) else (x.get("plan") or []))), None)
        series_href = ("/series/%s/" % _ss["slug"]) if _ss else ("https://www.youtube.com/playlist?list=" + se["playlist"] if se else "")
        if not se and _ss:
            p1 = _ss["parts"][0]
            se = {"name": _ss["name"], "video": p1["video"], "part": "Part 1: " + p1["title"], "playlist": _ss["playlist"], "related": True}
        if se:
            if se.get("related"):
                lede = "Go deeper with %s, our message series on %s. Start with %s." % (H.escape(se['name']), H.escape(_ss['theme'].lower()), H.escape(se['part']))
                btn = "Watch the Full Series"
            elif se.get("single"):
                series_href = "https://www.youtube.com/playlist?list=" + se["playlist"]
                lede = "Watch %s, the %s message at GateCity Buckhead that goes with this plan." % (H.escape(se['part']), H.escape(se['name']))
                btn = "More from %s" % H.escape(se['name'])
            else:
                lede = "This plan grew out of our %s series at GateCity Buckhead. Start with %s, then watch the rest of the series." % (H.escape(se['name']), H.escape(se['part']))
                btn = "Watch the Full Series"
            series_html = f"""<section class="tight wwj-band">
  <div class="wrap split wide-left">
    <a class="msg-thumb" href="https://www.youtube.com/watch?v={se['video']}&list={se['playlist']}" data-yt-embed="{se['video']}" target="_blank" rel="noopener">
      <img src="https://i.ytimg.com/vi/{se['video']}/maxresdefault.jpg" alt="{H.escape(se['name'])} {H.escape(se['part'])}" loading="lazy">
      <span class="play" aria-hidden="true"></span>
    </a>
    <div>
      <div class="eyebrow">{'The Message' if se.get('single') else 'The Message Series'}</div>
      <h2>{H.escape(se['name'])}.</h2>
      <p class="lede">{lede}</p>
      <div class="btn-row"><a class="btn btn-primary" href="{series_href}"{' target="_blank" rel="noopener"' if series_href.startswith('http') else ''}>{btn} <span class="arrow">&rarr;</span></a></div>
    </div>
  </div>
</section>
"""
            extra_html += series_html
        bk = pl.get("book")
        if bk:
            amz = LINKS[bk["link"]]
            wb = (' <a class="btn btn-outline" href="%s" target="_blank" rel="noopener">Free Companion Workbook (PDF)</a>' % bk["workbook"]) if bk.get("workbook") else ""
            extra_html += f"""<section class="tight wwj-band">
  <div class="wrap split">
    <a class="book-cover plan-book" href="{amz}" target="_blank" rel="noopener"><img src="/assets/img/books/{bk['cover']}.jpg" alt="{H.escape(bk['title'])} by {H.escape(bk['by'])}" loading="lazy"></a>
    <div>
      <div class="eyebrow">The Book</div>
      <h2>{H.escape(bk['title'])}.</h2>
      <div class="by" style="font-weight:600;color:var(--green-ink);margin-bottom:12px">{H.escape(bk['by'])}</div>
      <p class="lede">{H.escape(bk['desc'])} Go deeper than the plan with the full book.</p>
      <div class="btn-row"><a class="btn btn-primary" href="{amz}" target="_blank" rel="noopener">Get the Book on Amazon <span class="arrow">&rarr;</span></a>{wb}</div>
    </div>
  </div>
</section>
"""
        if pl.get("blogs"):
            bymap = {p["slug"]: p for p in load_posts()}
            bcards = "\n".join(post_card(bymap[b]) for b in pl["blogs"] if b in bymap)
            heading = "Read more from the series." if se and not se.get("single") else "Read more on this theme."
            extra_html += f"""<section class="tight">
  <div class="wrap">
    <div class="eyebrow">From the Blog</div>
    <h2>{heading}</h2>
    <div class="cards">
{bcards}
    </div>
  </div>
</section>
"""
        if extra_html:
            body = body.replace('<!--EXTRA-->', extra_html, 1)
        body = body.replace('<!--EXTRA-->', '').replace('{CTA_DEEPER}', CTA_DEEPER).replace('{{CTA_DEEPER}}', CTA_DEEPER)
        key = "plan:" + pl["slug"]
        desc = "%s: a free %s Bible plan from GateCity Buckhead. %s" % (pl["title"], days.lower() if pl.get("days") else "", pl["subtitle"] + ".")
        pages[key] = (("plans/%s/index.html" % pl["slug"]), "%s | Free Bible Plan | GateCity Buckhead" % pl["title"], desc.replace("  ", " "), True, body)
        cards.append(f"""      <div class="card">
        <div class="card-img wide"><img src="/assets/img/plans/yv/{pl['id']}.jpg" alt="{H.escape(pl['title'])}" loading="lazy"></div>
        <div class="card-body">
          <div class="card-when">{days}</div>
          <h3>{H.escape(pl['title'])}</h3>
          <p>{H.escape(pl['subtitle'])}</p>
          <div class="card-links"><a class="card-link" href="/plans/{pl['slug']}/">See the plan <span class="arrow">&rarr;</span></a></div>
        </div>
      </div>""")
    hub = """<div class="pagehead">
  <div class="wrap">
    <div class="eyebrow on-dark">Free Bible Plans</div>
    <h1>Read the Bible with us.</h1>
    <p class="lede">Free reading plans from GateCity Buckhead in the Bible App, from a few days on prayer and money to the whole Bible in 100 days.</p>
    <div class="eyebrow on-dark" style="margin-top:22px">Start a plan</div>
    <div class="btn-row plan-starts">%(STARTS)s</div>
    <p style="color:rgba(255,255,255,.75);font-size:14px;margin-top:10px">Each opens free in the Bible App by YouVersion. <a href="#all-plans" style="color:inherit;text-decoration:underline">See all plans</a>.</p>
  </div>
</div>

<section id="all-plans">
  <div class="wrap">
    <div class="cards">
%(CARDS)s
      <div class="card">
        <div class="card-img wide"><img src="/assets/img/plans/songs-of-ascent.jpg?v=2" alt="Read the Songs of Ascent with us" loading="lazy"></div>
        <div class="card-body">
          <div class="card-when">Read along on our site</div>
          <h3>The Songs of Ascent</h3>
          <p>Psalms 120 to 134, with the passages built in.</p>
          <div class="card-links"><a class="card-link" href="/songs-of-ascent/">Open the reading plan <span class="arrow">&rarr;</span></a></div>
        </div>
      </div>
    </div>
  </div>
</section>

""" % {"CARDS": "\n".join(cards), "STARTS": "".join(
        '<a class="btn %s" href="%s" target="_blank" rel="noopener">%s%s</a>' % (
            "btn-primary" if i == 0 else "btn-ghost", byslug[s]["url"], H.escape(lbl), ' <span class="arrow">&rarr;</span>' if i == 0 else "")
        for i, (s, lbl) in enumerate(HUB_STARTS) if s in byslug)}
    pages["plan:hub"] = ("plans/index.html", "Free Bible Plans | GateCity Buckhead", "Free Bible reading plans from GateCity Buckhead in the Bible App: prayer, money, holiness, Jesus, and the whole Bible in 100 days.", True, hub)
    return pages


# Event search markup. Each event is added to the pages listed in "pages" and drops off
# automatically once its end time has passed (on the next build).
_GCB = {"@type": "Organization", "name": "GateCity Buckhead", "url": "https://gatecitybuckhead.com/"}
_AIS = {"@type": "Place", "name": "Atlanta International School (secondary school building)",
        "address": {"@type": "PostalAddress", "streetAddress": "2890 N Fulton Dr NE", "addressLocality": "Atlanta",
                    "addressRegion": "GA", "postalCode": "30305", "addressCountry": "US"}}
EVENTS = [
    {"pages": ["christmas-eve", "events"], "ld": {
        "@type": "Event",
        "name": "Christmas Eve Candlelight Service",
        "description": "A family-friendly Christmas Eve candlelight service in Buckhead, Atlanta. Kids and parents worship together to classic carols and modern favorites, with a brief message, followed by Christmas cookies. Everyone is welcome.",
        "startDate": "2026-12-24T17:00:00-05:00",
        "endDate": "2026-12-24T18:00:00-05:00",
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "location": _AIS,
        "image": ["https://gatecitybuckhead.com/assets/img/christmas-eve-hero.jpg"],
        "organizer": _GCB,
        "performer": {"@type": "PerformingGroup", "name": "GateCity Buckhead Worship"},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD", "availability": "https://schema.org/InStock",
                   "url": "https://gatecitybuckhead.com/christmas-eve/", "validFrom": "2026-11-03T00:00:00-05:00"},
        "isAccessibleForFree": True}},
    {"pages": ["cohort", "events"], "ld": {
        "@type": "Event",
        "name": "Your Walk with Jesus Webinar",
        "description": "A free, live 50-minute webinar on Zoom with Pastors Hazen and Hannah Stevens. Walk through five everyday practices for following Jesus and take your next step.",
        "startDate": "2026-12-29T20:00:00-05:00",
        "endDate": "2026-12-29T20:50:00-05:00",
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode",
        "location": {"@type": "VirtualLocation", "url": "https://gatecitybuckhead.com/cohort#masterclass"},
        "image": ["https://gatecitybuckhead.com/assets/img/cohort-hero-community.jpg"],
        "organizer": _GCB,
        "performer": [{"@type": "Person", "name": "Hazen Stevens"}, {"@type": "Person", "name": "Hannah Stevens"}],
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD", "availability": "https://schema.org/InStock",
                   "url": "https://gatecitybuckhead.com/cohort#masterclass", "validFrom": "2026-11-22T00:00:00-05:00"},
        "isAccessibleForFree": True}},
]


def event_ld(slug):
    import json
    now = datetime.datetime.now(datetime.timezone.utc)
    evs = [dict(e["ld"]) for e in EVENTS if slug in e["pages"]
           and datetime.datetime.fromisoformat(e["ld"]["endDate"]) > now]
    if not evs:
        return ""
    return '\n<script type="application/ld+json">%s</script>\n' % json.dumps(
        {"@context": "https://schema.org", "@graph": evs}, ensure_ascii=False).replace("</", "<\\/")


def _et(d):
    """A post date (YYYY-MM-DD) as 8am Eastern with the right offset, for search markup."""
    from zoneinfo import ZoneInfo
    return datetime.datetime.combine(datetime.date.fromisoformat(d[:10]), datetime.time(8, 0),
                                     ZoneInfo("America/New_York")).isoformat()


# Author byline + bio shown on blog posts (DRAFT bios, pending Hazen's OK, Dec 17 2026).
AUTHORS = {
    "Hazen Stevens": {
        "photo": "/assets/img/team/hazen.jpg",
        "title": "Lead Pastor, GateCity Buckhead",
        "bio": "Hazen Stevens is a pastor, church planter and disciple-maker with more than two decades of Spirit-led ministry, from jail cells and citywide prayer movements to mission fields around the world. He has written books including Culture of Hunger, Manifest, Conversations and Transformed, and is completing a master's at Asbury Theological Seminary. Hazen and his wife, Hannah, are raising four children in Atlanta.",
    },
    "Hannah Stevens": {
        "photo": "/assets/img/team/hannah.jpg",
        "title": "Co-Pastor, GateCity Buckhead",
        "bio": "",  # waiting on Hannah's OK; card stays hidden while empty
    },
}

# Question-and-answer markup for blog posts that answer a question in their opening.
# The answer is the post's first full paragraph (skipping "Adapted from..." notes), so it
# always matches what readers see on the page.
QA_POSTS = {
    "the-shepherd-king-of-an-eternal-kingdom": "Why did the angels appear to shepherds?",
    "who-is-jesus": "Who is Jesus?",
    "is-jesus-god": "Is Jesus God?",
    "is-god-real": "Is God real?",
    "what-is-the-nicene-creed": "What is the Nicene Creed?",
    "how-to-read-the-bible": "How do I start reading the Bible?",
    "how-to-pray-for-your-husband": "How do I pray for my husband?",
    "how-to-pray-for-your-wife": "How do I pray for my wife?",
    "how-to-pray-for-your-family": "How do I pray for my family?",
    "how-to-pray-for-your-church": "How do I pray for my church?",
    "how-to-pray-for-your-legacy": "How do I pray for my legacy?",
    "how-to-pray-for-a-prodigal-child": "How do I pray for a prodigal child?",
    "prayer-and-fasting": "What is prayer and fasting?",
    "what-is-the-rapture": "What is the rapture?",
    "what-is-the-millennium": "What is the millennium?",
    "signs-of-the-end-times": "Is the end near?",
    "who-is-the-antichrist": "Who is the Antichrist?",
    "near-and-far-prophecy": "What is near and far prophecy?",
    "israel-in-the-end-times": "What happens to Israel in the end times?",
    "9-gifts-of-the-holy-spirit": "What are the 9 gifts of the Holy Spirit?",
    "does-the-holy-spirit-live-in-me": "Does the Holy Spirit live in me?",
    "how-to-be-filled-with-the-holy-spirit": "How are you filled with the Holy Spirit?",
    "how-to-be-saved": "How are you saved?",
    "how-to-fast-biblically": "What is biblical fasting?",
    "how-to-hear-gods-voice": "How do you hear God's voice?",
    "how-to-pray-for-your-daughter": "How do I pray for my daughter?",
    "how-to-pray-for-your-son": "How do I pray for my son?",
    "is-the-holy-spirit-a-person": "Is the Holy Spirit a person?",
    "pray-without-ceasing": "What does it mean to pray without ceasing?",
    "prayer-closet": "What is a prayer closet?",
    "what-does-it-mean-to-be-born-again": "What does it mean to be born again?",
    "what-happens-when-you-die": "What happens when you die?",
    "what-is-a-non-denominational-church": "What is a non-denominational church?",
    "what-is-corporate-prayer": "What is corporate prayer?",
    "what-is-grace": "What is grace?",
    "what-is-intercessory-prayer": "What is intercessory prayer?",
    "what-is-revival": "What is revival?",
    "what-is-sin": "What is sin?",
    "what-is-speaking-in-tongues": "What is speaking in tongues?",
    "what-is-the-gospel": "What is the gospel?",
    "what-is-worship": "What is worship?",
    "what-does-selah-mean": "What does selah mean?",
    "what-does-amen-mean": "What does amen mean?",
    "what-does-hallelujah-mean": "What does hallelujah mean?",
    "what-does-hosanna-mean": "What does hosanna mean?",
    "the-towel-before-the-title-understanding-the-five-fold-ministry": "What is the five-fold ministry?",
    "types-of-prayer": "What are the types of prayer?",
    "kairos-moment": "What is a kairos moment?",
    "spiritual-self-defense": "What is spiritual warfare?",
    "the-baptism-of-water-and-fire": "What is the baptism of fire?",
}


def _first_answer(body):
    import html as H
    for raw in re.findall(r"<p[^>]*>(.*?)</p>", body, re.S):
        t = H.unescape(re.sub(r"<[^>]+>", "", raw)).strip()
        t = re.sub(r"\s+", " ", t)
        if len(t) > 60 and not t.lower().startswith("adapted from"):
            return t
    return ""


def qa_ld(p):
    import json
    q = QA_POSTS.get(p["slug"])
    a = _first_answer(p["body"]) if q else ""
    if not a:
        return ""
    ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}]}
    return '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")


def author_bits(p):
    """Top byline (photo, name, dates) and the end-of-post author card."""
    a = AUTHORS.get(p["author"])
    name = _html.escape(p["author"])
    dates = '<time datetime="%s">%s</time>' % (p["date"], nice_date(p["date"]))
    if p.get("updated") and p["updated"] != p["date"]:
        dates += '<span class="upd"><span class="sep">&middot;</span> Updated <time datetime="%s">%s</time></span>' % (p["updated"], nice_date(p["updated"]))
    if not a:
        top = '<span>By %s</span><span class="sep">&middot;</span>%s' % (name, dates)
        return top, ""
    top = ('<img class="post-avatar" src="%s" alt="" width="32" height="32">'
           '<span>By <a href="/our-team">%s</a></span><span class="sep">&middot;</span>%s') % (a["photo"], name, dates)
    if not a.get("bio"):
        return top, ""
    card = ('<aside class="author-card"><img src="%s" alt="%s" width="64" height="64" loading="lazy">'
            '<div><div class="author-name">%s</div><div class="author-title">%s</div><p>%s</p></div></aside>'
            ) % (a["photo"], name, name, _html.escape(a["title"]), _html.escape(a["bio"]))
    return top, card


def post_ld(p):
    """BlogPosting search markup: author, dates, image, and the publisher."""
    import json
    author = {"@type": "Person", "name": p["author"]}
    if p["author"] in AUTHORS:
        a = AUTHORS[p["author"]]
        author["jobTitle"] = a["title"]
        author["url"] = "https://gatecitybuckhead.com/our-team"
        author["image"] = BASE + a["photo"]
        if a.get("bio"):
            author["description"] = a["bio"]
    ld = {"@context": "https://schema.org", "@type": "BlogPosting",
          "headline": p["title"][:110],
          "description": p.get("description", ""),
          "image": [BASE + p["cover"]],
          "datePublished": _et(p["date"]),
          "dateModified": _et(p.get("updated", p["date"])),
          "author": author,
          "publisher": {"@type": "Organization", "name": "GateCity Buckhead", "url": "https://gatecitybuckhead.com/",
                        "logo": {"@type": "ImageObject", "url": "https://gatecitybuckhead.com/assets/img/logo.png"}},
          "mainEntityOfPage": "https://gatecitybuckhead.com/blog/" + p["slug"],
          "inLanguage": "en"}
    return '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")


def video_ld(s):
    """VideoObject search markup for every message on a series page (helps Google show the
    videos, and their YouTube chapters as key moments, for searches that land on our site)."""
    import json
    from yt_meta import YT
    vids = []
    for p in s["parts"]:
        m = YT.get(p["video"])
        if not m:
            print("  ! no yt_meta for %s (%s Part %s): add it to yt_meta.py" % (p["video"], s["name"], p["n"]))
            continue
        mins, secs = divmod(m["secs"], 60)
        vids.append({
            "@type": "VideoObject",
            "name": "%s | %s, Part %d" % (p["title"], s["name"], p["n"]),
            "description": "Part %d of the %s message series from GateCity Buckhead, a church in Buckhead, Atlanta. %s" % (p["n"], s["name"], s["lede"].replace("Our current series. ", "")),
            "thumbnailUrl": ["https://i.ytimg.com/vi/%s/hqdefault.jpg" % p["video"]],
            "uploadDate": m["date"] + m.get("time", "T12:00:00-05:00"),
            "duration": "PT%dM%dS" % (mins, secs),
            "embedUrl": "https://www.youtube.com/embed/%s" % p["video"],
            "url": "https://www.youtube.com/watch?v=%s" % p["video"],
            "inLanguage": "en",
            "publisher": {"@type": "Organization", "name": "GateCity Buckhead", "url": "https://gatecitybuckhead.com/",
                          "logo": {"@type": "ImageObject", "url": "https://gatecitybuckhead.com/assets/img/logo.png"}},
        })
    if not vids:
        return ""
    ld = {"@context": "https://schema.org", "@graph": vids}
    return '\n<script type="application/ld+json">%s</script>\n' % json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")


# Written summaries on series pages, so search engines and AI tools can read what each
# message is about. Each message is matched to its companion blog post; the summary is
# that post's description. New messages: add "summary" to the part in series_data.py.
PART_BLOGS = {
    ("manifest", 2): "walking-in-the-holy-spirit-amp-producing-lovenbsp",
    ("manifest", 3): "understanding-the-gifts-of-the-holy-spirit",
    ("manifest", 4): "spiritual-mothers-praying-beyond-the-story-you-can-see",
    ("manifest", 5): "the-towel-before-the-title-understanding-the-five-fold-ministry",
    ("manifest", 6): "of-one-accord-discovering-the-power-of-unity-in-your-home",
    ("manifest", 7): "grant-us-boldness",
    ("start-strong", 1): "start-strong-part-1-count-the-cost",
    ("start-strong", 2): "start-strong-part-2-sell-all-for-the-ultimate-riches",
    ("blessed-to-be-a-blessing", 1): "the-pilgrim-faith-of-abraham-blessed-to-be-a-blesssing",
    ("blessed-to-be-a-blessing", 4): "possessing-the-gates-gods-heart-for-the-nations",
    ("messiah", 2): "a-thousand-miles-to-kneel",
    ("messiah", 3): "messiah-god-in-the-flesh-will-come-again",
    ("wisdom-for-wealth", 1): "wisdom-for-wealth-how-to-master-money-before-it-masters-you",
    ("wisdom-for-wealth", 3): "wisdom-for-wealth-the-three-rules-that-produce-it",
    ("culture-of-hunger", 2): "hunger-for-the-word",
    ("culture-of-hunger", 3): "hunger-and-thirst-for-righteousness",
    ("incense-and-oil", 1): "the-desire-to-go-up",
    ("incense-and-oil", 2): "the-snare-is-broken",
    ("incense-and-oil", 3): "a-quieted-soul",
    ("incense-and-oil", 4): "unity-releases-blessing",
    ("detox", 2): "detox-part-two-remove",
}


def _part_summary(desc):
    d = re.sub(r"\s+", " ", desc.replace("\u2014", ", ").replace("\u2013", ", ")).strip()
    for a, b in (("In this week\u2019s blog, ", "In this message, "), ("In this week's blog, ", "In this message, "),
                 ("In this blog, ", "In this message, "), ("This week\u2019s blog ", "This message "), ("this week\u2019s blog", "this message")):
        d = d.replace(a, b)
    if not d.endswith((".", "?", "!")):
        cut = max(d.rfind(". "), d.rfind("? "), d.rfind("! "))
        d = d[:cut + 1] if cut > 40 else ""
    return d


def _transcript_html(slug, n):
    """Cleaned message transcript from transcripts-src/<slug>-<n>.md, as HTML (## = subhead)."""
    import html as H, os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "transcripts-src", "%s-%s.md" % (slug, n))
    if not os.path.exists(path):
        return ""
    out = []
    for block in open(path, encoding="utf-8").read().strip().split("\n\n"):
        b = block.strip()
        if not b:
            continue
        if b.startswith("## "):
            out.append("<h4>%s</h4>" % H.escape(b[3:].strip()))
        elif b.startswith('"') or b.startswith("\u201c") or b.startswith('..."'):
            out.append('<blockquote>%s</blockquote>' % H.escape(b))
        else:
            out.append("<p>%s</p>" % H.escape(b))
    return "\n".join(out)


def series_pages():
    import html as H
    from series_data import SERIES
    from plans_data import PLANS
    plans = {p["slug"]: p for p in PLANS}
    posts = {p["slug"]: p for p in load_posts()}
    pages, cards = {}, []
    for s in SERIES:
        n = len(s["parts"])
        p1 = s["parts"][0]
        yt_list = "https://www.youtube.com/playlist?list=" + s["playlist"]
        for p in s["parts"]:
            bs = PART_BLOGS.get((s["slug"], p["n"]))
            if bs and bs in posts:
                p.setdefault("summary", _part_summary(posts[bs].get("description", "")))
                p["blog"] = bs
        parts = "\n".join(f"""      <div class="card part-card">
        <a class="msg-thumb" href="https://www.youtube.com/watch?v={p['video']}&list={s['playlist']}" data-yt-embed="{p['video']}" target="_blank" rel="noopener"><img src="https://i.ytimg.com/vi/{p['video']}/hqdefault.jpg" alt="{H.escape(s['name'])} Part {p['n']}: {H.escape(p['title'])}" loading="lazy"><span class="play" aria-hidden="true"></span></a>
        <div class="card-body"><div class="card-when">Part {p['n']}</div><h3>{H.escape(p['title'])}</h3>{('<p>' + H.escape(p['summary']) + '</p>') if p.get('summary') else ''}{('<a class="card-link" href="/blog/' + p['blog'] + '">Read it as a blog <span class="arrow">&rarr;</span></a>') if p.get('blog') else ''}</div>
      </div>""" for p in s["parts"])
        qs = s.get("questions") or []
        qblock = ('\n<section class="tight plan-questions"><div class="wrap"><div class="eyebrow">Questions this series answers</div><ul class="plan-points">%s</ul></div></section>\n' % "".join("<li>%s</li>" % H.escape(q) for q in qs)) if qs else ""
        body = f"""<div class="pagehead">
  <div class="wrap">
    <div class="eyebrow on-dark">Message Series &middot; {n} Messages &middot; {H.escape(s['theme'])}</div>
    <h1>{H.escape(s['name'])}.</h1>
    <p class="lede">{H.escape(s['lede'])}</p>
  </div>
</div>
{qblock}
<section>
  <div class="wrap split wide-left">
    <a class="msg-thumb" href="https://www.youtube.com/watch?v={p1['video']}&list={s['playlist']}" data-yt-embed="{p1['video']}" target="_blank" rel="noopener">
      <img src="https://i.ytimg.com/vi/{p1['video']}/maxresdefault.jpg" alt="{H.escape(s['name'])} Part 1: {H.escape(p1['title'])}">
      <span class="play" aria-hidden="true"></span>
    </a>
    <div>
      <div class="eyebrow">Start Here</div>
      <h2>Part 1: {H.escape(p1['title'])}.</h2>
      <p class="lede">Press play to watch here, then keep going with the rest of the series below.</p>
      <div class="btn-row"><a class="btn btn-outline" href="{yt_list}" target="_blank" rel="noopener">Full Playlist on YouTube <span class="arrow">&rarr;</span></a></div>
    </div>
  </div>
</section>

<section class="tight wwj-band">
  <div class="wrap">
    <div class="eyebrow">Watch the Series</div>
    <h2>All {n} messages.</h2>
    <div class="cards">
{parts}
    </div>
  </div>
</section>
"""
        pl = s.get("plan")
        pl = [pl] if isinstance(pl, str) and pl else (pl or [])
        if pl:
            pcards = "\n".join(f"""      <a class="card" href="/plans/{plans[x]['slug']}/"><div class="card-img wide"><img src="/assets/img/plans/yv/{plans[x]['id']}.jpg" alt="{H.escape(plans[x]['title'])}" loading="lazy"></div><div class="card-body"><div class="card-when">{plans[x]['days']} days &middot; Free</div><h3>{H.escape(plans[x]['title'])}</h3><p>{H.escape(plans[x]['subtitle'])}</p><span class="card-link">See the plan <span class="arrow">&rarr;</span></span></div></a>""" for x in pl if x in plans)
            body += f"""
<section class="tight">
  <div class="wrap">
    <div class="eyebrow">Read Along</div>
    <h2>A free Bible plan to go with it.</h2>
    <p class="lede">Short daily readings in the Bible App by YouVersion, on your phone or computer.</p>
    <div class="cards">
{pcards}
    </div>
  </div>
</section>
"""
        tx = [(p, _transcript_html(s["slug"], p["n"])) for p in s["parts"]]
        tx = [(p, h) for p, h in tx if h]
        if tx:
            items = "\n".join(f"""      <details class="transcript">
        <summary><span class="card-when">Part {p['n']}</span> {H.escape(p['title'])}<span class="tx-open">Read the transcript</span></summary>
        <div class="transcript-body">
{h}
        </div>
      </details>""" for p, h in tx)
            body += f"""
<section class="tight transcripts">
  <div class="wrap">
    <div class="eyebrow">Read the Messages</div>
    <h2>Prefer to read?</h2>
    <p class="lede">Full transcripts, lightly edited so they read well.</p>
{items}
  </div>
</section>
"""
        bk = s.get("book")
        if bk:
            amz = LINKS[bk["link"]]
            wb = (' <a class="btn btn-outline" href="%s" target="_blank" rel="noopener">Free Companion Workbook (PDF)</a>' % bk["workbook"]) if bk.get("workbook") else ""
            chapters = ""
            if s.get("chapters"):
                chapters = '<ol class="plan-points">' + "".join("<li>%s</li>" % H.escape(c) for c in s["chapters"]) + "</ol>"
            body += f"""
<section class="tight wwj-band">
  <div class="wrap split">
    <a class="book-cover plan-book" href="{amz}" target="_blank" rel="noopener"><img src="/assets/img/books/{bk['cover']}.jpg" alt="{H.escape(s['name'])} by {H.escape(bk['by'])}" loading="lazy"></a>
    <div>
      <div class="eyebrow">The Book</div>
      <h2>{H.escape(s['name'])}.</h2>
      <div class="by" style="font-weight:600;color:var(--green-ink);margin-bottom:12px">{H.escape(bk['by'])}</div>
      <p class="lede">{H.escape(bk['desc'])}</p>
      {chapters}
      <div class="btn-row"><a class="btn btn-primary" href="{amz}" target="_blank" rel="noopener">Get the Book on Amazon <span class="arrow">&rarr;</span></a>{wb}</div>
    </div>
  </div>
</section>
"""
        bl = [posts[x] for x in s.get("blogs", []) if x in posts]
        if bl:
            body += f"""
<section class="tight">
  <div class="wrap">
    <div class="eyebrow">From the Blog</div>
    <h2>Read more from the series.</h2>
    <div class="cards">
{chr(10).join(post_card(p) for p in bl)}
    </div>
  </div>
</section>
"""
        body += "\n" + CTA_DEEPER
        body += video_ld(s)
        desc = "Watch the %s message series from GateCity Buckhead: %d messages on %s, plus %s." % (s["name"], n, s["theme"].lower(), "the book, a free Bible plan, and blog posts" if bk else "a free Bible plan and blog posts")
        pages["series:" + s["slug"]] = ("series/%s/index.html" % s["slug"], "%s: Watch the Series | GateCity Buckhead" % s["name"], desc, True, body)
        cards.append(f"""      <a class="card" href="/series/{s['slug']}/"><div class="card-img wide"><img src="https://i.ytimg.com/vi/{p1['video']}/hqdefault.jpg" alt="{H.escape(s['name'])}" loading="lazy"></div><div class="card-body"><div class="card-when">{n} messages &middot; {H.escape(s['theme'])}</div><h3>{H.escape(s['name'])}</h3><span class="card-link">Watch the series <span class="arrow">&rarr;</span></span></div></a>""")
    cur = next((x for x in SERIES if x.get("current")), None)
    feat = ""
    if cur:
        feat = f"""
<section class="tight wwj-band">
  <div class="wrap split wide-right">
    <a class="msg-thumb" href="/series/{cur['slug']}/"><img src="/assets/img/series/{cur['slug']}.jpg" alt="{H.escape(cur['name'])}" loading="lazy" style="opacity:1"></a>
    <div>
      <div class="eyebrow">Current Series</div>
      <h2>{H.escape(cur['name'])}.</h2>
      <p class="lede">{H.escape(cur['lede'])}</p>
      <div class="btn-row"><a class="btn btn-primary" href="/series/{cur['slug']}/">Watch the Series <span class="arrow">&rarr;</span></a></div>
    </div>
  </div>
</section>
"""
    hub = """<div class="pagehead">
  <div class="wrap">
    <div class="eyebrow on-dark">Watch</div>
    <h1>Message series.</h1>
    <p class="lede">Teaching from GateCity Buckhead in Atlanta on prayer, the Holy Spirit, perseverance, and walking with Jesus every day. Each series comes with a free Bible plan, blog posts, and often a book.</p>
  </div>
</div>
%s
<section>
  <div class="wrap">
    <div class="cards">
%s
    </div>
  </div>
</section>
""" % (feat, "\n".join(cards)) + CTA_DEEPER
    pages["series:hub"] = ("series/index.html", "Message Series | GateCity Buckhead", "Watch message series from GateCity Buckhead in Atlanta: the Holy Spirit, prayer, perseverance, forgiveness, and more, with free Bible plans and books.", True, hub)
    return pages


def questions_pages():
    """'Your Biggest Questions': /questions/ hub + one page per question (from questions_data.py)."""
    import html as H, json
    from questions_data import QUESTIONS
    from series_data import SERIES
    series = {s["slug"]: s for s in SERIES}
    pages, items = {}, []
    for q in QUESTIONS:
        body = f"""<div class="pagehead">
  <div class="wrap narrow">
    <div class="eyebrow on-dark"><a href="/questions/" style="color:inherit">Your Biggest Questions</a></div>
    <h1>{H.escape(q['q'])}</h1>
  </div>
</div>

<section class="tight">
  <div class="wrap narrow">
    <div class="q-answer">
      <div class="eyebrow">The short answer</div>
      <p class="lede">{H.escape(q['answer'])}</p>
    </div>
  </div>
</section>
"""
        if q.get("video"):
            body += f"""
<section class="tight">
  <div class="wrap narrow">
    <a class="msg-thumb" href="https://www.youtube.com/watch?v={q['video']}" data-yt-embed="{q['video']}" target="_blank" rel="noopener">
      <img src="https://i.ytimg.com/vi/{q['video']}/maxresdefault.jpg" alt="{H.escape(q.get('video_title', q['q']))}" loading="lazy">
      <span class="play" aria-hidden="true"></span>
    </a>
    <p style="margin-top:10px;font-size:15px;color:var(--muted, #5b6660)">{H.escape(q.get('video_title', ''))}</p>
  </div>
</section>
"""
        body += f"""
<section class="tight">
  <div class="wrap narrow post-body prose">
{q['body']}
    <h2>A prayer you can pray</h2>
    <p><em>{H.escape(q['prayer'])}</em></p>
  </div>
</section>
"""
        s = series.get(q.get("series"))
        bk = q.get("book")
        if bk:
            title, cover, link, desc = bk[:4]
            by = q.get('book_by', 'Hazen Stevens')
            amz = LINKS[link]
            watch = f'<a class="btn btn-outline" href="/series/{s["slug"]}/">Watch the {H.escape(s["name"])} Series <span class="arrow">&rarr;</span></a>' if s else ""
            body += f"""
<section class="tight wwj-band">
  <div class="wrap split">
    <a class="book-cover plan-book" href="{amz}" target="_blank" rel="noopener"><img src="/assets/img/books/{cover}.jpg" alt="{H.escape(title)} by {H.escape(by)}" loading="lazy"></a>
    <div>
      <div class="eyebrow">Go Deeper</div>
      <h2>{H.escape(title)}.</h2>
      <div class="by" style="font-weight:600;color:var(--green-ink);margin-bottom:12px">{H.escape(by)}</div>
      <p class="lede">{H.escape(desc)}</p>
      <div class="btn-row"><a class="btn btn-primary" href="{amz}" target="_blank" rel="noopener">Get the Book on Amazon <span class="arrow">&rarr;</span></a>{watch}</div>
    </div>
  </div>
</section>
"""
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["answer"]}}]}
        body += '\n<script type="application/ld+json">%s</script>\n' % json.dumps(ld)
        body += "\n" + CTA_DEEPER
        pages["q:" + q["slug"]] = ("questions/%s/index.html" % q["slug"], "%s | GateCity Buckhead" % q["q"], q["desc"], True, body)
        items.append(f"""      <a class="card q-card" href="/questions/{q['slug']}/"><div class="card-body"><h3>{H.escape(q['q'])}</h3><p>{H.escape(q['answer'].split('. ')[0])}.</p><span class="card-link">Read the answer <span class="arrow">&rarr;</span></span></div></a>""")
    hub = """<div class="pagehead">
  <div class="wrap">
    <div class="eyebrow on-dark">Resources</div>
    <h1>Your biggest questions.</h1>
    <p class="lede">Honest answers to the questions people ask most about God, the Bible, and following Jesus, from the teaching at GateCity Buckhead in Atlanta.</p>
  </div>
</div>

<section>
  <div class="wrap">
    <div class="cards">
%s
    </div>
  </div>
</section>
""" % "\n".join(items) + most_read_html() + CTA_DEEPER
    from questions_data import BLOG_QUESTIONS
    import os as _os
    more = ""
    for grp, qs in BLOG_QUESTIONS:
        lis = "".join('<li><a href="/blog/%s">%s</a></li>' % (s, H.escape(t)) for t, s in qs if _os.path.exists(_os.path.join(ROOT, "posts", s + ".html")))
        more += '<div><h3>%s</h3><ul class="plan-points">%s</ul></div>\n' % (H.escape(grp), lis)
    hub = hub.replace(CTA_DEEPER, """
<section class="tight">
  <div class="wrap">
    <div class="eyebrow">More Answers</div>
    <h2>More questions, answered.</h2>
    <div class="q-more">
%s    </div>
  </div>
</section>
""" % more + CTA_DEEPER, 1)
    pages["q:hub"] = ("questions/index.html", "Your Biggest Questions | GateCity Buckhead", "Answers to the questions people ask most about God, the Holy Spirit, forgiveness, prayer, and the Bible, from GateCity Buckhead in Atlanta.", True, hub)
    return pages


def teachings_pages():
    """'Short Teachings': /teachings/ hub + one page per short teaching (from teachings_data.py).
    Each page is built around the question the video answers, with VideoObject markup."""
    import html as H, json
    from teachings_data import TEACHINGS
    pages, items = {}, []
    pub = {"@type": "Organization", "name": "GateCity Buckhead", "url": "https://gatecitybuckhead.com/",
           "logo": {"@type": "ImageObject", "url": "https://gatecitybuckhead.com/assets/img/logo.png"}}
    for t in TEACHINGS:
        mins, secs = divmod(t["secs"], 60)
        body = f"""<div class="pagehead">
  <div class="wrap narrow">
    <div class="eyebrow on-dark"><a href="/teachings/" style="color:inherit">Short Teachings</a> &middot; {mins} min</div>
    <h1>{H.escape(t['title'])}</h1>
    <p class="lede">{H.escape(t['q'])}</p>
  </div>
</div>

<section class="tight">
  <div class="wrap narrow">
    <a class="msg-thumb" href="https://www.youtube.com/watch?v={t['video']}" data-yt-embed="{t['video']}" target="_blank" rel="noopener">
      <img src="https://i.ytimg.com/vi/{t['video']}/maxresdefault.jpg" alt="{H.escape(t['title'])}, a short teaching from Pastor Hazen Stevens" loading="lazy">
      <span class="play" aria-hidden="true"></span>
    </a>
  </div>
</section>

<section class="tight">
  <div class="wrap narrow">
    <div class="q-answer">
      <div class="eyebrow">The short answer</div>
      <p class="lede">{H.escape(t['answer'])}</p>
    </div>
  </div>
</section>

<section class="tight">
  <div class="wrap narrow post-body prose">
{t['body']}
    <p><strong>Scriptures:</strong> {H.escape(t['scriptures'])}</p>
    <h2>A prayer you can pray</h2>
    <p><em>{H.escape(t['prayer'])}</em></p>
    <h2>Watch the full message</h2>
    <p>This teaching comes from <a href="https://www.youtube.com/watch?v={t['full']}" target="_blank" rel="noopener">{H.escape(t['full_title'])}</a>, part of our Family Matters series in Ephesians.</p>
    <div class="btn-row"><a class="btn btn-primary" href="https://www.youtube.com/watch?v={t['full']}" target="_blank" rel="noopener">Watch the Full Message <span class="arrow">&rarr;</span></a><a class="btn btn-outline" href="/plans/family-matters/">Family Matters Bible Plan <span class="arrow">&rarr;</span></a></div>
  </div>
</section>
"""
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "VideoObject", "name": t["title"], "description": t["desc"],
             "thumbnailUrl": ["https://i.ytimg.com/vi/%s/maxresdefault.jpg" % t["video"]],
             "uploadDate": t["date"] + "T12:00:00-05:00", "duration": "PT%dM%dS" % (mins, secs),
             "embedUrl": "https://www.youtube.com/embed/%s" % t["video"],
             "url": "https://www.youtube.com/watch?v=%s" % t["video"], "inLanguage": "en", "publisher": pub},
            {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": t["q"],
             "acceptedAnswer": {"@type": "Answer", "text": t["answer"]}}]}]}
        body += '\n<script type="application/ld+json">%s</script>\n' % json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
        others = [o for o in TEACHINGS if o is not t]
        body += """
<section class="tight">
  <div class="wrap">
    <div class="eyebrow">Short Teachings</div>
    <h2>More answers in five minutes or less.</h2>
    <div class="cards">
%s
    </div>
  </div>
</section>
""" % "\n".join(f"""      <a class="card q-card" href="/teachings/{o['slug']}/"><div class="card-body"><h3>{H.escape(o['title'])}</h3><p>{H.escape(o['q'])}</p><span class="card-link">Watch and read <span class="arrow">&rarr;</span></span></div></a>""" for o in others)
        body += "\n" + CTA_DEEPER
        pages["t:" + t["slug"]] = ("teachings/%s/index.html" % t["slug"], "%s | Short Teaching | GateCity Buckhead" % t["title"], t["desc"], True, body)
        items.append(f"""      <a class="card q-card" href="/teachings/{t['slug']}/"><img src="https://i.ytimg.com/vi/{t['video']}/mqdefault.jpg" alt="{H.escape(t['title'])}" loading="lazy" style="width:100%;display:block;border-radius:10px 10px 0 0"><div class="card-body"><h3>{H.escape(t['title'])}</h3><p>{H.escape(t['q'])}</p><span class="card-link">Watch and read ({t['secs'] // 60} min) <span class="arrow">&rarr;</span></span></div></a>""")
    hub = """<div class="pagehead">
  <div class="wrap">
    <div class="eyebrow on-dark">Resources</div>
    <h1>Short teachings.</h1>
    <p class="lede">Three to five minute answers from Pastor Hazen Stevens to the questions people are asking about prayer, the Bible, shame, loneliness, and living close to God. Each one comes from a Sunday message at GateCity Buckhead in Atlanta.</p>
  </div>
</div>

<section>
  <div class="wrap">
    <div class="cards">
%s
    </div>
  </div>
</section>
""" % "\n".join(items) + CTA_DEEPER
    pages["t:hub"] = ("teachings/index.html", "Short Teachings | GateCity Buckhead", "Three to five minute Bible teachings from Pastor Hazen Stevens on prayer, studying the Bible, freedom from shame, loneliness, and living close to God.", True, hub)
    return pages


# Psalms with no plan of their own in psalms_data.py get the closest existing plan (Nov 22, 2026).
PSALM_DEFAULT_PLAN = {127: "family-matters", 128: "family-matters", 131: "the-surrendered-mind",
                      132: "gladness-in-god", 134: "gladness-in-god"}   # everything else: where-does-my-help-come-from


# Short segments of messages already on YouTube, for Psalms pages with no message of their own (Dec 23, 2026).
# (video, start second, end second, caption). Times come from the YouTube transcript of Incense & Oil, Part 1.
_ASCENT_CLIP = ("_88vD2fSZvI", 549, 677, "Watch (2 min): The Songs of Ascent, the songs Jesus grew up singing. Pastor Hazen Stevens")
PSALM_CLIPS = {n: _ASCENT_CLIP for n in (121, 123, 125, 126, 128, 129, 130, 132)}
PSALM_CLIPS[120] = ("_88vD2fSZvI", 839, 884, "Watch (1 min): From far from home to the courts of the Lord. Pastor Hazen Stevens")
PSALM_CLIPS[127] = ("_88vD2fSZvI", 717, 782, "Watch (1 min): Why Psalm 127 sits at the center of the Songs of Ascent. Pastor Hazen Stevens")
# Full messages that open at the reading of the psalm.
PSALM_START = {122: 1318, 133: 1022}
PSALM_CLIPS_LIVE = False   # Held Dec 23, 2026: watch the clips back and get Hazen's yes, then set True
if not PSALM_CLIPS_LIVE:
    PSALM_CLIPS, PSALM_START = {}, {}


def psalm_pages():
    """Psalm meaning pages: /psalms/ hub + /psalms/psalm-N-meaning/ (from psalms_data.py).
    First set: the Songs of Ascent, Psalms 120 to 134. Psalm text is the WEB (public domain)."""
    import html as H, json, re as _re
    from psalms_data import PSALMS, SOA_INTRO
    from plans_data import PLANS
    plans = {p["slug"]: p for p in PLANS}
    web = json.load(open(os.path.join(ROOT, "psalms_web.json"), encoding="utf-8"))

    def post_title(slug):
        try:
            m = _re.search(r"^title:\s*(.+)$", read("posts/%s.html" % slug), _re.M)
            return m.group(1).strip() if m else slug
        except Exception:
            return slug

    pages, items = {}, []
    for i, p in enumerate(PSALMS):
        n = p["n"]
        slug = "psalm-%d-meaning" % n
        _ps = (p.get("plans") or [PSALM_DEFAULT_PLAN.get(n, "where-does-my-help-come-from")])[0]
        _pl = plans.get(_ps) or plans["where-does-my-help-come-from"]
        _days = ("%d days, free" % _pl["days"]) if _pl.get("days") else "Free"
        yv_btn = (f'<div class="btn-row" style="margin-top:16px"><a class="btn btn-primary" href="{_pl["url"]}" target="_blank" rel="noopener">'
                  f'Start the Plan: {H.escape(_pl["title"])} <span class="arrow">&rarr;</span></a></div>'
                  f'<p style="margin:8px 0 0;font-size:14px;color:var(--ink-soft)">{_days} in the Bible App by YouVersion.</p>'
                  f'<div class="btn-row" style="margin-top:14px">{printable_btn("psalm-%d" % n, "Download Psalm %d to Pray (Free PDF)" % n, "btn-outline")}</div>')
        h1 = "Psalm %d Meaning: %s" % (n, p["title"])
        verses = "".join('<p><sup>%s</sup> %s</p>' % (v, H.escape(t)) for v, t in web[str(n)])
        body = f"""<div class="pagehead">
  <div class="wrap narrow">
    <div class="eyebrow on-dark"><a href="/psalms/" style="color:inherit">Songs of Ascent &middot; Psalm {n}</a></div>
    <h1>{H.escape(h1)}</h1>
    <p class="lede">A Song of Ascents &middot; {H.escape(p['by'])}</p>
  </div>
</div>

<section class="tight">
  <div class="wrap narrow">
    <div class="q-answer">
      <div class="eyebrow">The short answer</div>
      <p class="lede">{H.escape(p['answer'])}</p>
      {yv_btn}
    </div>
  </div>
</section>
"""
        if p.get("video"):
            vid, vt = p["video"]
            yt_t = "&amp;t=%ds" % PSALM_START[n] if n in PSALM_START else ""
            yt_s = ' data-yt-start="%d"' % PSALM_START[n] if n in PSALM_START else ""
            body += f"""
<section class="tight">
  <div class="wrap narrow">
    <a class="msg-thumb" href="https://www.youtube.com/watch?v={vid}{yt_t}" data-yt-embed="{vid}"{yt_s} target="_blank" rel="noopener">
      <img src="https://i.ytimg.com/vi/{vid}/maxresdefault.jpg" alt="{H.escape(vt)}" loading="lazy">
      <span class="play" aria-hidden="true"></span>
    </a>
    <p style="margin-top:10px;font-size:15px;color:var(--muted, #5b6660)">{H.escape(vt)}</p>
  </div>
</section>
"""
        elif n in PSALM_CLIPS:
            vid, start, end, vt = PSALM_CLIPS[n]
            body += f"""
<section class="tight">
  <div class="wrap narrow">
    <a class="msg-thumb" href="https://www.youtube.com/watch?v={vid}&amp;t={start}s" data-yt-embed="{vid}" data-yt-start="{start}" data-yt-end="{end}" target="_blank" rel="noopener">
      <img src="https://i.ytimg.com/vi/{vid}/maxresdefault.jpg" alt="{H.escape(vt)}" loading="lazy">
      <span class="play" aria-hidden="true"></span>
    </a>
    <p style="margin-top:10px;font-size:15px;color:var(--muted, #5b6660)">{H.escape(vt)}</p>
  </div>
</section>
"""
        deeper = []
        if p.get("blog"):
            deeper.append(f'<a href="/blog/{p["blog"]}">Read the full reflection: {H.escape(post_title(p["blog"]))}</a>')
        if p.get("video"):
            deeper.append(f'<a href="/series/incense-and-oil/">Watch the Incense &amp; Oil series on the Songs of Ascent</a>')
        for ps in p.get("plans", []):
            if ps in plans:
                deeper.append(f'<a href="/plans/{ps}/">Start the free {H.escape(plans[ps]["title"])} Bible plan</a>')
        deeper.append('<a href="/songs-of-ascent/">Read all fifteen with our Songs of Ascent reading plan</a>')
        if not p.get("video"):
            deeper.append('<a href="/series/incense-and-oil/">Watch the Incense &amp; Oil series on the Songs of Ascent</a>')
        prev_ = PSALMS[i - 1] if i > 0 else None
        next_ = PSALMS[i + 1] if i + 1 < len(PSALMS) else None
        nav = []
        if prev_:
            nav.append(f'<a class="btn btn-outline" style="white-space:normal;max-width:100%" href="/psalms/psalm-{prev_["n"]}-meaning/"><span class="arrow">&larr;</span> Psalm {prev_["n"]}: {H.escape(prev_["title"])}</a>')
        if next_:
            nav.append(f'<a class="btn btn-primary" style="white-space:normal;max-width:100%" href="/psalms/psalm-{next_["n"]}-meaning/">Psalm {next_["n"]}: {H.escape(next_["title"])} <span class="arrow">&rarr;</span></a>')
        body += f"""
<section class="tight">
  <div class="wrap narrow post-body prose">
    <h2>Psalm {n} (World English Bible)</h2>
    <blockquote class="psalm-text">{verses}</blockquote>
{p['body']}
    <h2>A question to sit with</h2>
    <p>{H.escape(p['prompt'])}</p>
    <h2>A prayer you can pray</h2>
    <p><em>{H.escape(p['prayer'])}</em></p>
    <div class="btn-row" style="margin:22px 0">{printable_btn("psalm-%d" % n, "Download This Prayer (PDF)")}</div>
    <h2>Go deeper</h2>
    <ul>{''.join('<li><p>%s</p></li>' % d for d in deeper)}</ul>
    <p><em>Scripture quotations are from the World English Bible (public domain).</em></p>
  </div>
  <div class="wrap narrow"><div class="btn-row" style="margin-top:28px">{''.join(nav)}</div></div>
</section>
"""
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": "What is the meaning of Psalm %d?" % n, "acceptedAnswer": {"@type": "Answer", "text": p["answer"]}}]}
        body += '\n<script type="application/ld+json">%s</script>\n' % json.dumps(ld)
        body += "\n" + CTA_DEEPER
        desc = "Psalm %d meaning: %s" % (n, p["answer"])
        if len(desc) > 300:
            desc = desc[:297].rsplit(" ", 1)[0] + "..."
        pages["ps:%d" % n] = ("psalms/%s/index.html" % slug, "%s | GateCity Buckhead" % h1, desc, True, body)
        items.append(f"""      <a class="card q-card" href="/psalms/{slug}/"><div class="card-body"><div class="eyebrow">Psalm {n}</div><h3>{H.escape(p['title'])}</h3><p>{H.escape(p['answer'].split('. ')[0])}.</p><span class="card-link">Read the meaning <span class="arrow">&rarr;</span></span></div></a>""")
    hub_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": "What are the Songs of Ascent?", "acceptedAnswer": {"@type": "Answer", "text": SOA_INTRO}}]}
    hub = f"""<div class="pagehead">
  <div class="wrap">
    <div class="eyebrow on-dark">Resources &middot; Psalms</div>
    <h1>The Songs of Ascent.</h1>
    <p class="lede">The meaning of Psalms 120 to 134, the pilgrim songs Israel sang on the climb to Jerusalem, from the Incense &amp; Oil series at GateCity Buckhead.</p>
  </div>
</div>

<section class="tight">
  <div class="wrap narrow">
    <div class="q-answer">
      <div class="eyebrow">What are the Songs of Ascent?</div>
      <p class="lede">{H.escape(SOA_INTRO)}</p>
    </div>
    <div class="btn-row" style="margin-top:20px"><a class="btn btn-primary" href="/songs-of-ascent/">Start the Reading Plan <span class="arrow">&rarr;</span></a><a class="btn btn-outline" href="/series/incense-and-oil/">Watch the Series</a></div>
  </div>
</section>

<section>
  <div class="wrap">
    <div class="cards">
%s
    </div>
  </div>
</section>
<script type="application/ld+json">{json.dumps(hub_ld)}</script>
""" % "\n".join(items) + CTA_DEEPER
    pages["ps:hub"] = ("psalms/index.html", "Songs of Ascent Meaning: Psalms 120 to 134 | GateCity Buckhead",
                       "What are the Songs of Ascent? The meaning of Psalms 120 to 134, the pilgrim songs Israel sang on the way up to Jerusalem, one psalm at a time.", True, hub)
    return pages


def main():
    head = read("partials/head.html")
    header = read("partials/header.html")
    footer = read("partials/footer.html")

    built = []
    gifts_function_data()
    gifts_email()
    blog_outs, blog_latest, blog_hero = render_blog(head, header, footer)
    GEN = plan_pages()
    GEN.update(series_pages())
    GEN.update(questions_pages())
    GEN.update(teachings_pages())
    GEN.update(psalm_pages())
    for k, v in GEN.items():
        PAGES[k] = v[:4]
    for slug, (out, title, desc, solid) in PAGES.items():
        body = GEN[slug][4] if slug in GEN else read("pages/%s.html" % slug)
        body = body.replace("{{BLOG_LATEST}}", blog_latest).replace("{{BLOG_HERO}}", blog_hero).replace("{{BLOG_LATEST_URL}}", "/blog/" + load_posts()[0]["slug"]).replace("{{BLOG_LATEST_TITLE}}", _html.escape(load_posts()[0]["title"])).replace("{{BLOG_LATEST_DESC}}", _html.escape(load_posts()[0].get("description", "")))
        body += ads_conversion(slug) + ga4_page_event(slug) + meta_pixel(slug)
        body += event_ld(slug)
        path = "/" + out.replace("index.html", "").replace(".html", "")
        page_head = fill(head, {"TITLE": title, "DESC": desc, "PATH": path,
                                **({"OG_IMAGE": BASE + PAGE_OG[slug]} if slug in PAGE_OG else {}),
                                "ROBOTS": '<meta name="robots" content="noindex">' if slug in NOINDEX else ""})
        body_class = "solid-header" if solid else ""
        doc = (
            "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n%s</head>\n<body class=\"%s\">\n%s\n%s\n%s\n</body>\n</html>\n"
            % (page_head, body_class, fill(header), fill(body), fill(footer))
        )
        dest = os.path.join(ROOT, out)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(doc)
        built.append(out)

    # sitemap
    urls = []
    for slug, (out, _t, _d, _s) in PAGES.items():
        if slug in NOINDEX:
            continue
        urls.append(BASE + "/" + out.replace("index.html", "").replace(".html", ""))
    today = datetime.date.today().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append("  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (u, today))
    for out, d in blog_outs:
        sm.append("  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (BASE + "/" + out.replace("index.html", "").replace(".html", ""), d))
    sm.append("</urlset>")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm) + "\n")

    print("Built %d pages:" % len(built))
    for b in built:
        print("  " + b)
    print("  sitemap.xml")


if __name__ == "__main__":
    main()

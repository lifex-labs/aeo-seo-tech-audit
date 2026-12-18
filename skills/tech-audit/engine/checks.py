import json, re, datetime, subprocess, os, threading
from bs4 import BeautifulSoup
from common import *

SECTIONS = [
    "Crawl & Index",
    "AI & Answer Engines",
    "On-page SEO",
    "Structured Data",
    "Speed (Lighthouse lab)",
    "Links & Security",
]
# id|sec|name|critical|scope(s=site,p=page)|pass rule|fix
_C = """robots|0|robots.txt in place|1|s|/robots.txt returns 200 as plain text|Serve a plain-text /robots.txt (HTTP 200) with User-agent groups and a Sitemap: line.
sitemap|0|XML sitemap found|1|s|At least one valid XML sitemap|Publish /sitemap.xml (or a sitemap index) listing every indexable URL with its final (non-redirecting) address.
sm_robots|0|Sitemap listed in robots.txt|0|s|robots.txt has a Sitemap: line|Add "Sitemap: https://<host>/sitemap.xml" to robots.txt.
soft404|0|Missing pages return 404|1|s|A made-up URL returns 404/410|Make unknown URLs return HTTP 404 (not 200 or a redirect to the homepage).
host|0|One preferred host (www/non-www)|0|s|The other www variant 301-redirects to the main host|301-redirect the www/non-www variant to the preferred host.
status|0|Page returns 200|1|p|Final HTTP status 200|Fix the page or remove/replace the URL in sitemaps and links.
redirects|0|No redirect hops|0|p|Listed URL loads without redirects (1 hop = warn)|Link and list the final URL directly; collapse redirect chains to one 301.
robots_ok|0|Allowed by robots.txt|1|p|Not disallowed for Googlebot or *|Remove the Disallow rule that matches this URL, or drop the URL from sitemaps if it is meant to be private.
indexable|0|Indexable (no noindex)|1|p|No noindex in meta robots or X-Robots-Tag|Remove noindex from <meta name="robots"> and the X-Robots-Tag header if the page should rank.
canonical|0|Canonical tag correct|1|p|One absolute rel=canonical pointing to itself|Add one <link rel="canonical" href="<absolute self URL>"> in <head>.
in_sitemap|0|Listed in sitemap|0|p|URL appears in an XML sitemap|Add the URL to the XML sitemap.
hreflang|0|hreflang valid|0|p|If used: absolute URLs incl. a self-reference|Use absolute hreflang URLs, include a self-referencing entry and x-default.
llms|1|llms.txt present|0|s|/llms.txt is markdown with a # title and links|Publish /llms.txt: "# Brand", a "> one-line summary", then sections of markdown links to key pages.
llms_full|1|llms-full.txt (optional)|0|s|/llms-full.txt exists (info only)|Optionally publish /llms-full.txt with the full text of key pages in markdown.
agents_md|1|AGENTS.md (optional)|0|s|/AGENTS.md or /agents.md exists (info only)|Optionally publish /AGENTS.md describing how AI agents should use the site.
ai_bots|1|AI crawlers allowed|1|s|Answer-engine bots (OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot, Googlebot, Bingbot) not blocked; training bots blocked = warn|Add User-agent groups that Allow: / for answer-engine bots in robots.txt; check CDN/WAF bot rules too.
raw_content|1|Content visible without JavaScript|1|p|150+ words in raw HTML (80+ on homepage)|Server-render or pre-render main content; AI crawlers do not run JavaScript.
snippets|1|Snippets allowed|0|p|No nosnippet / max-snippet:0|Remove nosnippet, max-snippet:0 and wide data-nosnippet wrappers so answer engines can quote the page.
q_headings|1|Question-style headings|0|p|Blog pages: 1+ H2/H3 phrased as a question|Phrase key H2/H3s as the questions buyers ask, answered in the first 40-60 words below.
lists|1|Lists or tables in content|0|p|Pages with 300+ words use lists or tables|Break steps, comparisons and specs into <ul>/<ol>/<table> so answers can be extracted.
byline|1|Author and date shown|0|p|Blog posts show an author and a date|Show author name and published/updated date; add article:published_time and JSON-LD author/datePublished.
fresh|1|Content freshness|0|p|Blog posts updated within 12 months|Review and update old posts; set dateModified when you do.
title|2|Title tag present|1|p|Non-empty <title>|Add a unique, descriptive <title>.
title_len|2|Title length|0|p|30-65 characters|Rewrite the title to 30-65 characters with the main topic first.
title_unique|2|Unique title|0|p|No other audited page shares the title|Give each page its own title.
desc|2|Meta description present|0|p|Non-empty meta description|Add <meta name="description"> summarising the page.
desc_len|2|Meta description length|0|p|70-160 characters|Rewrite the description to 70-160 characters.
h1|2|Exactly one H1|1|p|One <h1>|Use one <h1> stating the page topic; demote others to <h2>.
headings|2|Heading order|0|p|No skipped heading levels|Keep headings in order (H1 > H2 > H3) without skipping levels.
lang|2|Language declared|0|p|<html lang> set|Add lang="en" (or the right code) to <html>.
viewport|2|Mobile viewport|1|p|meta viewport width=device-width|Add <meta name="viewport" content="width=device-width, initial-scale=1">.
img_alt|2|Image alt text|0|p|All <img> have an alt attribute|Add descriptive alt text (alt="" only for decorative images).
og|2|Open Graph tags|0|p|og:title, og:description, og:image|Add og:title, og:description and og:image (1200x630) meta tags.
twitter|2|X/Twitter card|0|p|twitter:card present|Add <meta name="twitter:card" content="summary_large_image">.
sd_present|3|Structured data present|1|p|JSON-LD on the page|Add JSON-LD (schema.org) describing the page.
sd_valid|3|Structured data parses|1|p|All JSON-LD blocks are valid JSON|Fix the JSON syntax in the broken JSON-LD block(s).
sd_org|3|Organization & WebSite schema|0|p|Homepage has Organization and WebSite|Add Organization (name, url, logo, sameAs) and WebSite JSON-LD on the homepage.
sd_article|3|Article schema|0|p|Blog posts have Article/BlogPosting with headline, author, datePublished|Add BlogPosting JSON-LD with headline, author, datePublished, dateModified, image.
sd_breadcrumb|3|Breadcrumb schema|0|p|Inner pages have BreadcrumbList|Add BreadcrumbList JSON-LD matching the visible breadcrumb/path.
sd_faq|3|FAQ / HowTo schema|0|p|Q&A content is marked up (FAQPage/HowTo)|Wrap visible Q&A in FAQPage JSON-LD (questions must be visible on the page).
perf|4|Performance score|1|p|Lighthouse mobile >= 90 (50-89 warn)|Fix the top Lighthouse opportunities listed (images, render-blocking JS/CSS, unused JS).
lcp|4|Largest Contentful Paint|1|p|<= 2.5 s (<= 4 s warn)|Preload and compress the hero image/font, cut render-blocking resources, use a CDN.
cls|4|Layout shift (CLS)|1|p|<= 0.1 (<= 0.25 warn)|Set width/height on images and embeds; reserve space for banners and fonts.
tbt|4|Blocking time (TBT)|0|p|<= 200 ms (<= 600 ms warn)|Defer or remove heavy third-party and unused JavaScript.
weight|4|Page weight|0|p|<= 3 MB (<= 5 MB warn)|Compress images (WebP/AVIF), lazy-load below the fold, drop unused scripts.
a11y|4|Accessibility score|0|p|Lighthouse >= 90 (70-89 warn)|Fix the failing Lighthouse accessibility audits (contrast, labels, names).
bp|4|Best-practices score|0|p|Lighthouse >= 90 (70-89 warn)|Fix the failing Lighthouse best-practice audits (console errors, deprecated APIs).
lh_seo|4|Lighthouse SEO score|0|p|Lighthouse >= 90 (70-89 warn)|Fix the failing Lighthouse SEO audits.
https_redir|5|HTTP redirects to HTTPS|1|s|http:// homepage ends on https://|301-redirect all http:// requests to https://.
hsts|5|HSTS header|0|s|Strict-Transport-Security on homepage|Send Strict-Transport-Security: max-age=31536000; includeSubDomains.
https|5|Served over HTTPS|1|p|Final URL is https://|Serve the page over HTTPS only.
mixed|5|No mixed content|0|p|No http:// scripts, styles, frames or images on HTTPS page|Change http:// asset URLs to https:// (or protocol-relative).
compression|5|Compression on|0|p|HTML sent with gzip/br/zstd|Enable Brotli or gzip compression on the server/CDN.
broken|5|No broken internal links|1|p|Internal links (up to 50) return < 400|Fix or remove links that return 404/410/5xx.
internal|5|Internal links|0|p|3+ internal links on the page|Link to related pages with descriptive anchor text."""
CHECKS = [
    dict(zip(["id", "sec", "name", "crit", "scope", "rule", "fix"], l.split("|"))) for l in _C.splitlines()
]
for c in CHECKS:
    c["sec"] = int(c["sec"])
    c["crit"] = c["crit"] == "1"
BYID = {c["id"]: c for c in CHECKS}
PERF = {c["id"] for c in CHECKS if c["sec"] == 4}


def select_checks(spec):
    if spec in ("all", None, ""):
        return [c["id"] for c in CHECKS]
    if spec == "critical":
        return [c["id"] for c in CHECKS if c["crit"]]
    secs = {int(x) - 1 for x in str(spec).split(",")}
    return [c["id"] for c in CHECKS if c["sec"] in secs]


def R(s, e=""):
    return {"s": s, "e": str(e)[:400]}


def soup_of(html):
    return BeautifulSoup(html or "", "lxml")


def words(soup):
    s = soup_of(str(soup.find("main") or soup.find("article") or soup.body or soup))
    for t in s(["script", "style", "noscript", "template", "svg", "nav", "footer"]):
        t.decompose()
    return len(s.get_text(" ").split())


def ldjson(soup):
    out = []
    bad = 0
    for t in soup.find_all("script", type=re.compile("ld\\+json", re.I)):
        try:
            out.append(json.loads(t.string or t.get_text() or ""))
        except Exception:
            bad += 1
    items = []

    def walk(o):
        if isinstance(o, list):
            [walk(x) for x in o]
        elif isinstance(o, dict):
            items.append(o)
            for k in ("@graph", "mainEntity", "itemListElement"):
                if k in o:
                    walk(o[k])

    walk(out)
    return items, len(out), bad


def types(items):
    t = set()
    for i in items:
        v = i.get("@type")
        t |= set(v if isinstance(v, list) else [v])
    return {x for x in t if x}


ORG = {
    "Organization",
    "Corporation",
    "LocalBusiness",
    "OnlineBusiness",
    "OnlineStore",
    "NGO",
    "EducationalOrganization",
    "ProfessionalService",
}
ART = {"Article", "BlogPosting", "NewsArticle", "TechArticle", "Report", "ScholarlyArticle"}
QW = re.compile(r"^(what|how|why|when|which|who|where|can|does|do|is|are|should|will)\b|\?\s*$", re.I)
_lc = {}
_ll = threading.Lock()


def link_status(u, qc=False):
    with _ll:
        if u in _lc and not qc:
            return _lc[u]
    r = get(u, "HEAD", 15, tries=1)
    if not ok(r) or r.status_code in (403, 405, 501) or r.status_code >= 400:
        r = get(u, "GET", 25, tries=2 if qc else 1)
    s = r.status_code if ok(r) else 0
    with _ll:
        _lc[u] = s
    return s


def site_checks(d, want):
    o = d["origin"]
    rb = robots_parse((d.get("robots") or {}).get("text", ""))
    out = {}
    W = set(want)
    if "robots" in W:
        out["robots"] = (
            R("pass", "robots.txt found")
            if d["robots"].get("found")
            else R("fail", o + "/robots.txt not found (or HTML returned)")
        )
    leaves = [s for s in d["sitemaps"] if not s.get("fallback")]
    if "sitemap" in W:
        out["sitemap"] = (
            R("pass", "%d sitemap(s), %d URLs" % (len(leaves), sum(s["count"] for s in leaves)))
            if leaves
            else R("fail", "No XML sitemap at robots.txt or common paths")
        )
    if "sm_robots" in W:
        out["sm_robots"] = (
            R("pass", ", ".join(rb["sitemaps"])[:300])
            if rb["sitemaps"]
            else R("warn", "No Sitemap: line in robots.txt")
        )
    if "soft404" in W:
        r = get(o + "/getxeo-audit-missing-page-7f3a9c/", timeout=20)
        if not ok(r):
            out["soft404"] = R("na", "request failed")
        elif r.status_code in (404, 410):
            out["soft404"] = R("pass", "HTTP %d" % r.status_code)
        elif r.history:
            out["soft404"] = R("warn", "Unknown URL redirects to %s (HTTP %d)" % (r.url, r.status_code))
        else:
            out["soft404"] = R("fail", "Unknown URL returns HTTP %d (soft 404)" % r.status_code)
    if "host" in W:
        h = host(o)
        alt = h[4:] if h.startswith("www.") else "www." + h
        r = get("https://" + alt + "/", timeout=15, tries=1)
        if not ok(r):
            out["host"] = R("na", alt + " does not resolve/respond")
        elif host(r.url) == h:
            out["host"] = R("pass", "%s redirects to %s" % (alt, h))
        else:
            out["host"] = R(
                "warn", "%s serves its own copy (HTTP %d) instead of redirecting" % (alt, r.status_code)
            )
    f = d.get("files", {})
    if "llms" in W:
        t = (f.get("llms.txt") or {}).get("head", "")
        if not t:
            out["llms"] = R("fail", "/llms.txt not found")
        elif re.search(r"^#\s+\S", t, re.M) and re.search(r"\[[^\]]+\]\([^)]+\)", t):
            out["llms"] = R("pass", "/llms.txt found (%d bytes)" % f["llms.txt"]["size"])
        else:
            out["llms"] = R("warn", "/llms.txt found but missing a # title or markdown links")
    if "llms_full" in W:
        out["llms_full"] = (
            R("pass", "found (%d bytes)" % f["llms-full.txt"]["size"])
            if f.get("llms-full.txt", {}).get("found")
            else R("info", "not found (optional)")
        )
    if "agents_md" in W:
        a = [k for k in ("AGENTS.md", "agents.md") if f.get(k, {}).get("found")]
        out["agents_md"] = R("pass", "/" + a[0] + " found") if a else R("info", "not found (optional)")
    if "ai_bots" in W:
        home = o + "/"
        ans = ["OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot", "Googlebot", "Bingbot"]
        trn = ["GPTBot", "ClaudeBot", "Google-Extended", "Applebot-Extended"]
        ba = [b for b in ans if not robots_ok(rb, b, home)]
        bt = [b for b in trn if not robots_ok(rb, b, home)]
        out["ai_bots"] = (
            R("fail", "Blocked: " + ", ".join(ba + bt))
            if ba
            else (
                R("warn", "Training bots blocked: " + ", ".join(bt) + " (answer-engine bots allowed)")
                if bt
                else R("pass", "All %d AI/search bots allowed on /" % (len(ans) + len(trn)))
            )
        )
    if "https_redir" in W:
        r = get("http://" + host(o) + "/", timeout=20, tries=1)
        out["https_redir"] = (
            R("na", "could not be tested: this workspace only allows https:// connections")
            if not ok(r) and not direct_connection_works(o)
            else (
                R("warn", "http:// does not respond, so typed or old http links fail instead of redirecting")
                if not ok(r)
                else (
                    R("pass", "http:// -> " + r.url)
                    if r.url.startswith("https://")
                    else R("fail", "http:// stays on " + r.url)
                )
            )
        )
    if "hsts" in W:
        r = get(o + "/", timeout=20)
        hs = ok(r) and r.headers.get("strict-transport-security")
        out["hsts"] = R("pass", hs) if hs else R("warn", "No Strict-Transport-Security header")
    return out


def page_checks(url, d, want, html_cache=None, qc=False, stage=lambda p, s: None):
    W = set(want)
    o = {}
    rb = robots_parse((d.get("robots") or {}).get("text", ""))
    blocked = [a for a in (BOT_NAME, "*") if not robots_ok(rb, a, url)]
    if blocked:
        # respect robots.txt: report the block, but do not open the page
        for i in W:
            if BYID[i]["scope"] == "p" and i != "title_unique":
                o[i] = R("na", "not opened: robots.txt disallows it")
        if "robots_ok" in W:
            o["robots_ok"] = R("fail", "Disallowed for " + ", ".join(blocked) + " (page not opened)")
        return o, None
    r = get(url, timeout=30, tries=3 if qc else 2)
    if not ok(r):
        if "status" in W:
            o["status"] = R("fail", "Request failed: " + type(r).__name__)
        return o, None
    stage(25, "checking HTML")
    final = r.url
    html = r.text if "html" in r.headers.get("content-type", "html") else ""
    s = soup_of(html)
    kind = classify(url)
    meta = lambda n: (
        (
            s.find("meta", attrs={"name": re.compile("^" + n + "$", re.I)})
            or s.find("meta", attrs={"property": re.compile("^" + n + "$", re.I)})
            or {}
        ).get("content", "")
        if s
        else ""
    )
    path = urlparse(url).path
    listing = len([x for x in path.split("/") if x]) <= 1

    def put(i, *a):
        if i in W:
            o[i] = R(*a)

    put("status", *(("pass", "HTTP 200") if r.status_code == 200 else ("fail", "HTTP %d" % r.status_code)))
    h = len(r.history)
    put(
        "redirects",
        *(
            ("pass", "no redirect")
            if h == 0
            else ("warn", "1 hop -> " + final) if h == 1 else ("fail", "%d hops -> %s" % (h, final))
        )
    )
    bl = [a for a in ("Googlebot", "*") if not robots_ok(rb, a, url)]
    put("robots_ok", *(("fail", "Disallowed for " + ", ".join(bl)) if bl else ("pass", "allowed")))
    mr = " ".join(
        m.get("content", "")
        for m in s.find_all("meta", attrs={"name": re.compile("^(robots|googlebot)$", re.I)})
    ).lower()
    xr = r.headers.get("x-robots-tag", "").lower()
    put(
        "indexable",
        *(
            ("fail", "noindex in " + ("meta robots" if "noindex" in mr else "X-Robots-Tag"))
            if "noindex" in mr + xr
            else ("pass", "indexable")
        )
    )
    cs = [
        l.get("href", "").strip()
        for l in s.find_all(
            "link",
            rel=lambda v: v and "canonical" in [x.lower() for x in (v if isinstance(v, list) else [v])],
        )
    ]
    if "canonical" in W:
        if not cs:
            o["canonical"] = R("fail", "No rel=canonical")
        elif len(set(cs)) > 1:
            o["canonical"] = R("fail", "Multiple canonicals: " + ", ".join(cs))
        elif key(urljoin(final, cs[0])) == key(final):
            o["canonical"] = R(
                "pass" if cs[0].startswith("http") else "warn",
                cs[0] + ("" if cs[0].startswith("http") else " (relative URL)"),
            )
        else:
            cr = get(urljoin(final, cs[0]), timeout=20, tries=1)
            o["canonical"] = (
                R("fail", "Points to %s which returns %s" % (cs[0], cr.status_code if ok(cr) else "error"))
                if not ok(cr) or cr.status_code != 200
                else R("warn", "Canonicalised to another URL: " + cs[0])
            )
    if "in_sitemap" in W:
        ks = d.get("_smkeys") or {
            key(u) for sm in d["sitemaps"] if not sm.get("fallback") for u in sm["urls"]
        }
        d["_smkeys"] = ks
        o["in_sitemap"] = (
            R("pass", "listed") if key(url) in ks or key(final) in ks else R("warn", "Not in any XML sitemap")
        )
    hl = s.find_all("link", hreflang=True)
    if "hreflang" in W:
        if not hl:
            o["hreflang"] = R("na", "not used")
        else:
            rel = [l.get("href", "") for l in hl if not l.get("href", "").startswith("http")]
            selfref = any(key(urljoin(final, l.get("href", ""))) == key(final) for l in hl)
            o["hreflang"] = (
                R("pass", "%d alternates" % len(hl))
                if not rel and selfref
                else R("warn", ("relative URLs; " if rel else "") + ("" if selfref else "no self-reference"))
            )
    wc = words(s)
    o["_words"] = wc
    put(
        "raw_content",
        *(
            ("pass", "%d words in raw HTML" % wc)
            if wc >= (80 if kind == "home" else 150)
            else (
                ("warn", "%d words in raw HTML" % wc)
                if wc >= 50
                else ("fail", "only %d words without JavaScript" % wc)
            )
        )
    )
    ns = s.find_all(attrs={"data-nosnippet": True})
    put(
        "snippets",
        *(
            ("fail", "nosnippet/max-snippet:0 set")
            if "nosnippet" in mr + xr or "max-snippet:0" in (mr + xr).replace(" ", "")
            else ("warn", "%d data-nosnippet blocks" % len(ns)) if ns else ("pass", "snippets allowed")
        )
    )
    hs = [x.get_text(" ", strip=True) for x in s.find_all(["h2", "h3"])]
    qh = [x for x in hs if QW.search(x)]
    put(
        "q_headings",
        *(
            ("pass", '%d question headings, e.g. "%s"' % (len(qh), qh[0][:80]))
            if qh
            else ("warn" if kind == "blog" and not listing else "info", "no question-style H2/H3")
        )
    )
    li = [
        u
        for u in s.find_all(["ul", "ol"])
        if len(u.find_all("li", recursive=False)) >= 3 and not u.find_parent(["nav", "footer", "header"])
    ]
    tb = s.find_all("table")
    put(
        "lists",
        *(
            ("pass", "%d lists, %d tables" % (len(li), len(tb)))
            if li or tb
            else ("warn", "no lists or tables in %d words" % wc) if wc >= 300 else ("info", "short page")
        )
    )
    items, nld, bad = ldjson(s)
    ty = types(items)
    post = kind == "blog" and not listing
    au = bool(
        meta("author")
        or s.find(attrs={"rel": "author"})
        or s.find(class_=re.compile("author|byline", re.I))
        or any(i.get("author") for i in items)
    )
    dt = (
        meta("article:published_time")
        or meta("article:modified_time")
        or next(
            (
                str(i.get("dateModified") or i.get("datePublished"))
                for i in items
                if i.get("dateModified") or i.get("datePublished")
            ),
            "",
        )
        or ((s.find("time") or {}).get("datetime", "") if s.find("time") else "")
    )
    if "byline" in W:
        o["byline"] = (
            R("na", "not a blog post")
            if not post
            else (
                R("pass", "author + date")
                if au and dt
                else (
                    R("warn", "missing " + ("author" if not au else "date"))
                    if au or dt
                    else R("fail", "no author or date")
                )
            )
        )
    if "fresh" in W:
        if not post:
            o["fresh"] = R("na", "not a blog post")
        else:
            m = re.search(r"(\d{4})-(\d{2})-(\d{2})", dt)
            if not m:
                o["fresh"] = R("na", "no machine-readable date")
            else:
                age = (datetime.date.today() - datetime.date(*map(int, m.groups()))).days
                o["fresh"] = R(
                    "pass" if age <= 365 else "warn", "last dated %s (%d days ago)" % (m.group(0), age)
                )
    t = s.title.get_text(strip=True) if s.title else ""
    o["_title"] = t
    put("title", *(("pass", t) if t else ("fail", "missing <title>")))
    L = len(t)
    q = '%d chars: "%s"' % (L, t[:90])
    put("title_len", *(("pass", q) if 30 <= L <= 65 else ("warn", q) if 10 <= L <= 100 else ("fail", q)))
    ds = meta("description").strip()
    o["_desc"] = ds
    L = len(ds)
    put("desc", *(("pass", ds[:160]) if ds else ("fail", "missing meta description")))
    q = '%d chars: "%s"' % (L, ds[:60] + ("..." if L > 60 else ""))
    put("desc_len", *(("pass", q) if 70 <= L <= 160 else ("warn", q) if 30 <= L <= 320 else ("fail", q)))
    h1 = s.find_all("h1")
    put(
        "h1",
        *(
            ("pass", h1[0].get_text(" ", strip=True)[:100])
            if len(h1) == 1
            else ("fail", "no <h1>") if not h1 else ("warn", "%d H1s" % len(h1))
        )
    )
    lv = [int(x.name[1]) for x in s.find_all(re.compile("^h[1-6]$"))]
    sk = [(a, b) for a, b in zip(lv, lv[1:]) if b > a + 1]
    put(
        "headings",
        *(
            ("warn", "skips e.g. H%d -> H%d (%d times)" % (sk[0][0], sk[0][1], len(sk)))
            if sk
            else ("pass", "%d headings in order" % len(lv))
        )
    )
    lg = (s.html or {}).get("lang", "") if s.html else ""
    put("lang", *(("pass", lg) if lg else ("fail", "no lang attribute")))
    vp = meta("viewport")
    put(
        "viewport",
        *(
            ("pass", vp)
            if "width=device-width" in vp.replace(" ", "")
            else ("fail", "missing/invalid viewport")
        )
    )
    im = s.find_all("img")
    na = [i.get("src", "")[-60:] for i in im if not i.has_attr("alt")]
    put(
        "img_alt",
        *(
            ("na", "no images")
            if not im
            else (
                ("pass", "%d images" % len(im))
                if not na
                else (
                    "warn" if len(na) <= max(1, len(im) // 10) else "fail",
                    "%d of %d images lack alt, e.g. %s" % (len(na), len(im), na[0]),
                )
            )
        )
    )
    og = [k for k in ("og:title", "og:description", "og:image") if not meta(k)]
    put(
        "og",
        *(
            ("pass", "complete")
            if not og
            else ("fail", "none") if len(og) == 3 else ("warn", "missing " + ", ".join(og))
        )
    )
    put("twitter", *(("pass", meta("twitter:card")) if meta("twitter:card") else ("warn", "no twitter:card")))
    md = bool(s.find(attrs={"itemscope": True}))
    put(
        "sd_present",
        *(
            ("pass", "%d JSON-LD blocks: %s" % (nld + bad, ", ".join(sorted(ty))[:200]))
            if nld + bad
            else ("warn", "microdata only") if md else ("fail", "no structured data")
        )
    )
    put(
        "sd_valid",
        *(
            ("na", "none")
            if not nld + bad
            else ("fail", "%d invalid JSON-LD block(s)" % bad) if bad else ("pass", "all valid")
        )
    )
    if "sd_org" in W:
        o["sd_org"] = (
            R("na", "not homepage")
            if kind != "home"
            else (
                R("pass", "Organization + WebSite")
                if ty & ORG and "WebSite" in ty
                else (
                    R("warn", "missing " + ("WebSite" if ty & ORG else "Organization"))
                    if ty & ORG or "WebSite" in ty
                    else R("fail", "no Organization/WebSite")
                )
            )
        )
    if "sd_article" in W:
        if not post:
            o["sd_article"] = R("na", "not a blog post")
        else:
            a = [
                i
                for i in items
                if set(i.get("@type") if isinstance(i.get("@type"), list) else [i.get("@type")]) & ART
            ]
            miss = [k for k in ("headline", "author", "datePublished") if a and not a[0].get(k)]
            o["sd_article"] = (
                R("fail", "no Article/BlogPosting")
                if not a
                else R("warn", "missing " + ", ".join(miss)) if miss else R("pass", str(a[0].get("@type")))
            )
    put(
        "sd_breadcrumb",
        *(
            ("na", "homepage")
            if kind == "home"
            else ("pass", "BreadcrumbList") if "BreadcrumbList" in ty else ("warn", "no BreadcrumbList")
        )
    )
    put(
        "sd_faq",
        *(
            ("pass", "FAQ/HowTo markup")
            if ty & {"FAQPage", "QAPage", "HowTo"}
            else (
                ("warn", "%d question headings but no FAQPage" % len(qh))
                if len(qh) >= 3
                else ("info", "no Q&A content")
            )
        )
    )
    put("https", *(("pass", "https") if final.startswith("https://") else ("fail", "served over http")))
    if "mixed" in W:
        act = [
            t.get("src") or t.get("href")
            for t in s.find_all(["script", "iframe", "link"])
            if (
                t.get("src")
                or (t.get("href") if t.name == "link" and "stylesheet" in (t.get("rel") or []) else "")
                or ""
            ).startswith("http://")
        ]
        pas = [
            t.get("src")
            for t in s.find_all(["img", "source", "video", "audio"])
            if (t.get("src") or "").startswith("http://")
        ]
        o["mixed"] = (
            R("na", "http page")
            if not final.startswith("https://")
            else (
                R("fail", "http:// " + act[0])
                if act
                else R("warn", "http:// " + pas[0]) if pas else R("pass", "none")
            )
        )
    ce = r.headers.get("content-encoding", "")
    put("compression", *(("pass", ce) if ce else ("warn", "no gzip/br")))
    links = list(
        dict.fromkeys(
            norm(urljoin(final, a["href"]))
            for a in s.find_all("a", href=True)
            if not a["href"].startswith(("#", "mailto:", "tel:", "javascript:"))
        )
    )
    il = [u for u in links if u.startswith("http") and same_site(u, d["origin"]) and "/cdn-cgi/" not in u]
    put(
        "internal",
        *(
            ("pass", "%d internal links" % len(il))
            if len(il) >= 3
            else ("warn", "%d internal links" % len(il)) if il else ("fail", "no internal links")
        )
    )
    if "broken" in W:
        stage(45, "checking links")
        bad = []
        for u in [x for x in il if robots_ok(rb, BOT_NAME, x)][:50]:
            st = link_status(u, qc)
            if st == 0 or st == 404 or st == 410 or st >= 500:
                bad.append("%s (%s)" % (u, st or "error"))
        o["broken"] = (
            R("fail", "%d broken: " % len(bad) + "; ".join(bad[:5]))
            if bad
            else R("pass", "%d links OK" % min(50, len([x for x in il if robots_ok(rb, BOT_NAME, x)])))
        )
    return o, {"final": final, "kind": kind, "code": r.status_code}


def lighthouse(url, wd, mark, timeout=200, tries=2, log=None):
    lh = os.path.join(ENGINE, "node_modules", ".bin", "lighthouse")
    err = "not run"
    for i in range(tries):
        f = os.path.join(wd, "lh_%s.json" % mark)
        cmd = [
            "env",
            "CHROME_PATH=%s" % (chrome() or ""),  # tells Lighthouse which Chrome to start
            lh,
            url,
            "--quiet",
            "--output=json",
            "--output-path=" + f,
            "--only-categories=performance,accessibility,best-practices,seo",
            "--max-wait-for-load=45000",
            "--chrome-flags=" + " ".join(CFLAGS + ["--getxeo-run=" + mark]),
        ]
        p = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            _, e = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            e = "timeout after %ds" % timeout
        subprocess.run(["pkill", "-f", "getxeo-run=" + mark])
        j = jload(f)
        if os.path.exists(f):
            os.remove(f)
        if j and not j.get("runtimeError") and j["categories"]["performance"]["score"] is not None:
            a = j["audits"]
            v = lambda k: a.get(k, {}).get("numericValue")
            sc = lambda k: round((j["categories"][k]["score"] or 0) * 100)
            opp = sorted(
                [
                    x
                    for x in a.values()
                    if (x.get("details") or {}).get("type") == "opportunity"
                    and (x.get("score") or 1) < 0.9
                    and (x["details"].get("overallSavingsMs") or 0) > 100
                ],
                key=lambda x: -x["details"]["overallSavingsMs"],
            )
            return {
                "perf": sc("performance"),
                "a11y": sc("accessibility"),
                "bp": sc("best-practices"),
                "seo": sc("seo"),
                "lcp": v("largest-contentful-paint"),
                "cls": v("cumulative-layout-shift"),
                "tbt": v("total-blocking-time"),
                "fcp": v("first-contentful-paint"),
                "weight": v("total-byte-weight"),
                "opps": [
                    "%s (~%.1fs)" % (x["title"], x["details"]["overallSavingsMs"] / 1000) for x in opp[:3]
                ],
            }
        err = (j or {}).get("runtimeError", {}).get("message") or (e or "")[-300:] or "no result"
    return {"error": err}


def perf_checks(m, want):
    W = set(want)
    o = {}
    if "error" in m:
        for i in PERF & W:
            o[i] = R("na", "Lighthouse could not complete: " + m["error"][:150])
        return o

    def g(i, v, p, w, txt, hi=True):
        if i in W:
            o[i] = R(
                "pass" if (v >= p if hi else v <= p) else "warn" if (v >= w if hi else v <= w) else "fail",
                txt,
            )

    tip = ("; fix first: " + "; ".join(m["opps"][:2])) if m.get("opps") else ""
    g("perf", m["perf"], 90, 50, "%d/100 mobile%s" % (m["perf"], tip))
    g("lcp", m["lcp"], 2500, 4000, "%.1f s" % (m["lcp"] / 1000), False)
    g("cls", m["cls"], 0.1, 0.25, "%.3f" % m["cls"], False)
    g("tbt", m["tbt"], 200, 600, "%d ms" % m["tbt"], False)
    g("weight", m["weight"], 3e6, 5e6, "%.1f MB" % (m["weight"] / 1e6), False)
    g("a11y", m["a11y"], 90, 70, "%d/100" % m["a11y"])
    g("bp", m["bp"], 90, 70, "%d/100" % m["bp"])
    g("lh_seo", m["seo"], 90, 70, "%d/100" % m["seo"])
    return o

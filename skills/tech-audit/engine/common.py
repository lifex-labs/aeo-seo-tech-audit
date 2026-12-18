import json, os, re, sys, time, threading, glob, shutil, signal, subprocess
from urllib.parse import urljoin, urlparse, urldefrag
import socket
import requests

requests.packages.urllib3.disable_warnings()
ENGINE = os.path.dirname(os.path.abspath(__file__))
BOT_NAME = "GetXEOTechAuditBot"
UA = "Mozilla/5.0 (compatible; GetXEOTechAuditBot/1.0)"
_tl = threading.local()


class AnonymousSession(requests.Session):
    """Visits pages as an anonymous visitor, and never uses logins saved on the computer."""

    def __init__(self):
        super().__init__()
        self.auth = lambda request: request  # stops the library from looking up a saved login

    def rebuild_auth(self, prepared_request, response):
        prepared_request.headers.pop("Authorization", None)  # the same, after a redirect


def S():
    s = getattr(_tl, "s", None)
    if not s:
        s = AnonymousSession()
        s.headers.update(
            {
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en",
            }
        )
        _tl.s = s
    return s


def get(url, method="GET", timeout=20, redirects=True, tries=2):
    err = None
    for i in range(tries):
        try:
            return S().request(method, url, timeout=timeout, allow_redirects=redirects)
        except requests.RequestException as e:
            err = e
            time.sleep(1 + i)
    return err


def ok(r):
    return isinstance(r, requests.Response)


def network_blocked(r):
    # the workspace's own proxy refused the connection: says nothing about the website itself
    return isinstance(r, requests.exceptions.ProxyError)


def no_internet():
    # True where nothing can be reached, as in ChatGPT's command sandbox before the user approves it.
    return not any(ok(get("https://%s/" % h, timeout=10)) for h in ("registry.npmjs.org", "pypi.org"))


def direct_connection_works(site):
    # False where every visit must go through an HTTPS-only gateway, as in some cloud workspaces.
    # An http:// address can't be tested there.
    try:
        socket.create_connection((host(site), 443), timeout=5).close()
        return True
    except OSError:
        return False


def jload(p, d=None):
    try:
        return json.load(open(p))
    except Exception:
        return d


def jsave(p, o):
    t = p + ".tmp"
    json.dump(o, open(t, "w"), indent=1)
    os.replace(t, p)


def host(u):
    return urlparse(u).netloc.lower()


def same_site(u, o):
    return host(u).removeprefix("www.") == host(o).removeprefix("www.")


def norm(u):
    u = urldefrag(u.strip())[0]
    return u + "/" if not urlparse(u).path else u


def page_id(u):
    return norm(u).split("://", 1)[-1].removeprefix("www.").rstrip("/").lower()


def is_text(r):
    return "html" not in r.headers.get("content-type", "") and not r.text.lstrip()[:1] == "<"


CHALLENGE = re.compile(
    r"cf-challenge|challenge-platform|cf_chl_|<title>Just a moment|Attention Required! \| Cloudflare|_Incapsula_Resource|px-captcha|captcha-delivery\.com|DDoS protection by|sgcaptcha|Request unsuccessful\. Incapsula",
    re.I,
)
BLOG = r"/(blogs?|articles?|news|insights?|resources?|posts?|guides?|learn|stories|journal|updates|knowledge(-base)?|library|academy|press|podcasts?|case-stud(y|ies))(/|$)"
PROD = r"/(products?|platform|solutions?|features?|services?|pricing|plans|use-?cases?|offerings?|industr(y|ies)|integrations?|apps?|tools?|shop|store|collections?|catalog|capabilities)(/|$)"
UTIL = r"/(privacy|terms|refund|cookie|legal|shipping|shipment|disclaimer|gdpr|imprint|impressum|polic(y|ies)|tos|eula|returns?|thank-?you|thanks|confirmation|login|sign-?in|sign-?up|register|cart|checkout|account|search|forms?)[-/_a-z0-9]*/?$"


def classify(u):
    p = urlparse(u).path.lower()
    if p in ("", "/"):
        return "home"
    if re.search(BLOG, p):
        return "blog"
    if re.search(PROD, p):
        return "product"
    return "other"


def section(u):
    s = [x for x in urlparse(u).path.split("/") if x]
    return "/" + s[0] + "/" if s else "/"


def robots_parse(txt):
    G = []
    cur = None
    ua = False
    sm = []
    for l in (txt or "").splitlines():
        l = l.split("#", 1)[0].strip()
        if ":" not in l:
            continue
        k, v = [x.strip() for x in l.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not ua or cur is None:
                cur = {"ua": [], "rules": []}
                G.append(cur)
            cur["ua"].append(v.lower())
            ua = True
        else:
            ua = False
            if k in ("allow", "disallow") and cur is not None:
                cur["rules"].append((k, v))
            elif k == "sitemap":
                sm.append(v)
    return {"groups": G, "sitemaps": sm}


def robots_ok(rb, agent, url):
    a = agent.lower()
    p = urlparse(url)
    path = (p.path or "/") + ("?" + p.query if p.query else "")
    g = [x for x in rb["groups"] if any(u != "*" and u in a for u in x["ua"])] or [
        x for x in rb["groups"] if "*" in x["ua"]
    ]
    best = None
    for k, v in [r for x in g for r in x["rules"]]:
        if not v:
            continue
        rx = "^" + re.escape(v).replace(r"\*", ".*")
        if rx.endswith(r"\$"):
            rx = rx[:-2] + "$"
        if re.match(rx, path) and (best is None or len(v) > best[0] or (len(v) == best[0] and k == "allow")):
            best = (len(v), k)
    return best is None or best[1] == "allow"


def chrome():
    mac = ".app/Contents/MacOS/"
    found = []
    for root in ("/opt/pw-browsers",):
        for name in ("chrome", "Google Chrome for Testing"):
            found += sorted(glob.glob(root + "/**/" + name, recursive=True))
    names = [
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "/Applications/Google Chrome" + mac + "Google Chrome",
        "/Applications/Chromium" + mac + "Chromium",
    ]
    for c in [*names, *found]:
        if c and (shutil.which(c) or (os.path.isfile(c) and os.access(c, os.X_OK))):
            return shutil.which(c) or c


def chrome_flags():
    f = ["--headless=new", "--disable-gpu", "--disable-dev-shm-usage", "--no-first-run", "--hide-scrollbars"]
    # Chrome refuses to start its sandbox as root, and setup.sh records containers where it cannot start at all
    if (hasattr(os, "geteuid") and os.geteuid() == 0) or os.path.exists(ENGINE + "/.no-chrome-sandbox"):
        f.append("--no-sandbox")
    return f


CFLAGS = chrome_flags()


def print_command(mode, *args, mark="pdf"):
    """Command that makes headless Chrome print a PDF ("pdf") or return a page's HTML ("dom")."""
    options = {"chrome": chrome(), "flags": CFLAGS + ["--getxeo-run=" + mark]}
    return ["node", ENGINE + "/pdf.mjs", json.dumps(options), mode, *args]


def render_dom(url, mark="dom", timeout=75):
    try:
        return subprocess.run(
            print_command("dom", url, mark=mark),
            capture_output=True,
            text=True,
            timeout=timeout,
        ).stdout
    except Exception:
        subprocess.run(["pkill", "-f", "getxeo-run=" + mark])
        return None

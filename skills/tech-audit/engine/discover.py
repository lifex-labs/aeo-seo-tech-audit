import sys, gzip, re, os
from concurrent.futures import ThreadPoolExecutor
from common import *
from checks import soup_of, words
import cards


def say(m):
    print(m, flush=True)


def text_file(u):
    r = get(u, timeout=20)
    return r.text if ok(r) and r.status_code == 200 and is_text(r) and r.text.strip() else ""


def parse_sm(u):
    r = get(u, timeout=30)
    if not ok(r) or r.status_code != 200:
        return None, []
    b = r.content
    if b[:2] == b"\x1f\x8b":
        try:
            b = gzip.decompress(b)
        except Exception:
            pass
    t = b.decode("utf-8", "ignore")
    k = "index" if "<sitemapindex" in t else "urlset" if "<urlset" in t else None
    return k, (
        [
            x.strip().replace("&amp;", "&")
            for x in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", t, re.S)
        ]
        if k
        else []
    )


def main(site, wd):
    os.makedirs(wd, exist_ok=True)
    site = site.strip()
    if not re.match(r"https?://", site):
        site = "https://" + site
    res = {"input": site, "auditable": False}
    if os.path.exists(wd + "/sitemaps.json"):
        os.remove(wd + "/sitemaps.json")

    def stop(why):
        res["reason"] = why
        jsave(wd + "/discovery.json", res)
        say("NOT AUDITABLE: " + why)
        sys.exit(2)

    say("[1/6] Checking the website is reachable...")
    r = get(site, timeout=25)
    if network_blocked(r) or (not ok(r) and no_internet()):
        res["reason"] = "network blocked"
        jsave(wd + "/discovery.json", res)
        say(
            "NETWORK BLOCKED: this command has no internet access, so it could not open "
            + host(site)
            + ". The website itself was not tested."
        )
        sys.exit(4)
    if not ok(r) and site.startswith("https://"):
        r = get("http://" + site[8:], timeout=25)
    if not ok(r):
        stop(
            "The website couldn't be reached (%s). Check the address and that the site is online."
            % type(r).__name__
        )
    p = urlparse(r.url)
    o = "%s://%s" % (p.scheme, p.netloc)
    res.update(final=r.url, origin=o, code=r.status_code)
    if r.status_code in (401, 403, 407, 429, 503) or (
        CHALLENGE.search(r.text[:300000]) and words(soup_of(r.text)) < 200
    ):
        stop(
            "The site's firewall or bot protection blocks automated visits (HTTP %d). This bot never bypasses protections. The site owner can allow the user agent %s and try again."
            % (r.status_code, BOT_NAME)
        )
    if r.status_code >= 400:
        stop("The homepage returns an error (HTTP %d)." % r.status_code)
    say(
        "      OK: %s (HTTP %d)%s"
        % (r.url, r.status_code, " - redirected from " + site if host(r.url) != host(site) else "")
    )
    say("[2/6] Reading robots.txt...")
    rr = get(o + "/robots.txt", timeout=20)
    rb = {"url": o + "/robots.txt", "found": False, "text": ""}
    if ok(rr) and rr.status_code == 200 and is_text(rr):
        rb.update(found=True, text=rr.text[:300000])
    elif ok(rr) and rr.status_code >= 500:
        stop(
            "robots.txt returns a server error (HTTP %d), which tells every crawler to stay away."
            % rr.status_code
        )
    res["robots"] = rb
    P = robots_parse(rb["text"])
    for a in (BOT_NAME, "*"):
        if not robots_ok(P, a, o + "/"):
            stop(
                "robots.txt blocks %s from the homepage. This bot respects robots.txt, so it cannot audit this site."
                % ("all generic crawlers (User-agent: *)" if a == "*" else BOT_NAME)
            )
    say(
        "      %s"
        % (
            "found, %d rule groups, %d sitemap line(s)" % (len(P["groups"]), len(P["sitemaps"]))
            if rb["found"]
            else "not found (all crawling allowed)"
        )
    )
    say("[3/6] Checking content is readable without JavaScript...")
    w = words(soup_of(r.text))
    res["home_words"] = w
    if w < 40:
        dom = render_dom(r.url, "disc")
        rw = words(soup_of(dom)) if dom else None
        if rw is not None and rw >= w + 60:
            stop(
                "The homepage only shows its content after JavaScript runs (%d words in the raw HTML vs %d rendered). AI crawlers such as GPTBot, ClaudeBot and PerplexityBot do not run JavaScript, so they see a nearly empty page. Fix: server-side render or pre-render the site, then run the audit again."
                % (w, rw)
            )
        if rw is not None and rw < 40:
            stop("The homepage has almost no readable text (%d words), even after rendering." % max(w, rw))
    say("      OK: %d words in raw HTML" % w)
    say("[4/6] Looking for llms.txt, llms-full.txt and AGENTS.md...")
    F = {}
    for f in ("llms.txt", "llms-full.txt", "AGENTS.md", "agents.md"):
        t = text_file(o + "/" + f)
        F[f] = {"found": bool(t), "size": len(t), "head": t[:4000]}
    res["files"] = F
    say("      " + ", ".join("%s %s" % (k, "found" if v["found"] else "missing") for k, v in F.items()))
    say("[5/6] Finding sitemaps...")
    seen = set()
    leaves = []
    idx = []
    lvl = [(u, "robots.txt") for u in P["sitemaps"]] + [
        (o + x, "common path")
        for x in (
            "/sitemap.xml",
            "/sitemap_index.xml",
            "/sitemap-index.xml",
            "/wp-sitemap.xml",
            "/sitemap/sitemap.xml",
            "/sitemaps.xml",
        )
    ]
    with ThreadPoolExecutor(8) as ex:
        for depth in range(4):
            lvl = [(u, s) for u, s in dict(lvl).items() if u not in seen][:400]
            seen |= {u for u, _ in lvl}
            if not lvl:
                break
            nxt = []
            for (u, src), (k, locs) in zip(lvl, ex.map(lambda x: parse_sm(x[0]), lvl)):
                if k == "index":
                    idx.append({"url": u, "children": len(locs), "source": src})
                    nxt += [(x, "index") for x in locs]
                elif k == "urlset":
                    us = list(dict.fromkeys(norm(x) for x in locs if same_site(x, o)))
                    leaves.append({"url": u, "source": src, "count": len(us), "urls": us})
            lvl = nxt
    if not leaves:
        s = soup_of(r.text)
        us = list(dict.fromkeys(norm(urljoin(r.url, a["href"])) for a in s.find_all("a", href=True)))
        us = [
            u
            for u in us
            if u.startswith("http")
            and same_site(u, o)
            and not re.search(r"\.(pdf|jpe?g|png|zip|svg|webp)$", u, re.I)
        ]
        leaves.append(
            {
                "url": "Links on the homepage (no sitemap found)",
                "source": "fallback",
                "fallback": True,
                "count": len(us),
                "urls": us,
            }
        )
    res.update(
        sitemaps=leaves,
        indexes=idx,
        auditable=True,
        total=len({page_id(u) for l in leaves for u in l["urls"]}),
    )
    for i, l in enumerate(leaves, 1):
        say("      %d. %s - %d URLs" % (i, l["url"], l["count"]))
    say(
        "[6/6] Done: %d sitemap(s)%s, %d unique URLs."
        % (len(leaves), " via %d index file(s)" % len(idx) if idx else "", res["total"])
    )
    jsave(wd + "/discovery.json", res)
    say("AUDITABLE")
    cards.show(res)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

"""Runs Lighthouse and returns the numbers the speed checks use."""

import json, os, subprocess
from common import ENGINE, CFLAGS, chrome, jload


def lighthouse(url, wd, mark, timeout=200, tries=2, log=None):
    err = "not run"
    for i in range(tries):
        f = os.path.join(wd, "lh_%s.json" % mark)
        options = {"chrome": chrome(), "flags": CFLAGS + ["--getxeo-run=" + mark]}
        cmd = ["node", os.path.join(ENGINE, "lighthouse.mjs"), json.dumps(options), url, f]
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

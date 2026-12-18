import sys, os, re, time, json, signal, threading, subprocess, random, hashlib
from concurrent.futures import ThreadPoolExecutor
from common import *
import checks as C
from speed import lighthouse

LK = threading.Lock()


class Run:
    def __init__(s, wd, spec):
        s.wd = wd
        s.d = jload(wd + "/discovery.json")
        s.urls = jload(wd + "/selection.json")["urls"]
        s.want = C.select_checks(spec)
        s.spec = spec
        s.rid = "%x" % random.getrandbits(32)
        os.makedirs(wd + "/pages", exist_ok=True)
        s.P = {
            "state": "running",
            "phase": "site checks",
            "spec": spec,
            "total": len(s.urls),
            "done": 0,
            "started": time.time(),
            "pages": [{"n": i + 1, "url": u, "pct": 0, "stage": "queued"} for i, u in enumerate(s.urls)],
        }
        s.save()
        # resume: keep finished pages only if this folder holds the same pages and checks
        k = hashlib.sha256(json.dumps([s.urls, s.want]).encode()).hexdigest()
        f = wd + "/resume-check.txt"
        s.resume = os.path.exists(f) and open(f).read() == k
        open(f, "w").write(k)

    def finished(s, i):
        r = jload("%s/pages/%03d.json" % (s.wd, i + 1)) if s.resume else None
        return r if r and r.get("url") == s.urls[i] and "qc" in r else None

    def save(s):
        with LK:
            s.P["updated"] = time.time()
            jsave(s.wd + "/progress.json", s.P)

    def stage(s, i, pct, st):
        s.P["pages"][i].update(pct=pct, stage=st)
        s.save()

    def maker(s, i):
        r = s.finished(i)
        if r:
            with LK:
                s.P["done"] += 1
            return r
        u = s.urls[i]
        t0 = time.time()
        st = lambda p, x: s.stage(i, p, x)
        st(10, "fetching")
        o, meta = C.page_checks(u, s.d, s.want, stage=st)
        if meta and C.PERF & set(s.want):
            st(50, "waiting for Lighthouse")
            with s.lhsem:
                st(60, "Lighthouse")
                m = lighthouse(u, s.wd, "%s-%d" % (s.rid, i))
            o.update(C.perf_checks(m, s.want))
            o["_lh"] = m
        res = {"url": u, "meta": meta, "checks": o, "secs": round(time.time() - t0)}
        jsave("%s/pages/%03d.json" % (s.wd, i + 1), res)
        with LK:
            s.P["done"] += 1
        s.stage(i, 90, "awaiting QC")
        return res

    def checker(s, i, res):
        # independent re-verification of every failed/warned finding
        if "qc" in res:
            s.stage(i, 100, "done")
            return res
        bad = [k for k, v in res["checks"].items() if not k.startswith("_") and v["s"] in ("fail", "warn")]
        s.stage(i, 92, "QC re-check")
        q = {"rechecked": len(bad), "overturned": [], "confirmed": 0}
        np = [k for k in bad if k not in C.PERF]
        if np:
            o2, _ = C.page_checks(res["url"], s.d, np, qc=True)
            for k in np:
                if k in o2 and o2[k]["s"] != res["checks"][k]["s"] and o2[k]["s"] in ("pass", "na", "info"):
                    res["checks"][k] = dict(o2[k], e=o2[k]["e"] + " (passed on QC re-check)")
                    q["overturned"].append(k)
                else:
                    q["confirmed"] += 1
        pf = [k for k in bad if k in C.PERF]
        if pf and "error" not in res["checks"].get("_lh", {"error": 1}):
            s.stage(i, 95, "QC Lighthouse re-run")
            with s.lhsem:
                m = lighthouse(res["url"], s.wd, "%s-q%d" % (s.rid, i))
            if "error" not in m and m["perf"] > res["checks"]["_lh"]["perf"]:
                o2 = C.perf_checks(m, s.want)
                res["checks"]["_lh"] = m
                for k in pf:
                    if o2[k]["s"] != res["checks"][k]["s"]:
                        q["overturned"].append(k)
                for k, v in o2.items():
                    res["checks"][k] = dict(v, e=v["e"] + " (best of 2 runs)")
            q["confirmed"] += len([k for k in pf if k not in q["overturned"]])
        util = re.search(UTIL, res["url"], re.I)
        for k, v in res["checks"].items():
            if k.startswith("_"):
                continue
            if v["s"] == "fail" and not v["e"].strip():
                v["s"] = "warn"
                v["e"] = "unverified finding"
            if (
                util
                and v["s"] in ("fail", "warn")
                and k
                in (
                    "indexable",
                    "snippets",
                    "sd_present",
                    "sd_breadcrumb",
                    "robots_ok",
                    "in_sitemap",
                    "lh_seo",
                    "q_headings",
                    "lists",
                    "raw_content",
                    "internal",
                    "og",
                    "twitter",
                )
            ):
                v["s"] = "info"
                v["e"] += " (legal/utility page: usually intentional, not scored)"
                q.setdefault("intent", []).append(k)
        res["qc"] = q
        jsave("%s/pages/%03d.json" % (s.wd, i + 1), res)
        s.stage(i, 100, "done")
        return res

    def go(s):
        open(s.wd + "/run.pid", "w").write("%d %s" % (os.getpid(), s.rid))
        s.lhsem = threading.Semaphore(2)
        site = C.site_checks(s.d, s.want)
        jsave(s.wd + "/site.json", site)
        s.P["phase"] = "auditing pages"
        s.save()
        out = [None] * len(s.urls)
        with ThreadPoolExecutor(5) as mk, ThreadPoolExecutor(5) as ck:
            fm = {mk.submit(s.maker, i): i for i in range(len(s.urls))}
            fc = []
            for f in fm:
                i = fm[f]
                try:
                    fc.append((i, ck.submit(s.checker, i, f.result())))
                except Exception as e:
                    s.stage(i, 100, "error: %s" % str(e)[:80])
                    out[i] = {
                        "url": s.urls[i],
                        "checks": {"status": C.R("fail", "audit error: %s" % e)},
                        "meta": None,
                    }
            s.P["phase"] = "QC checker"
            s.save()
            for i, f in fc:
                try:
                    out[i] = f.result()
                except Exception as e:
                    out[i] = jload("%s/pages/%03d.json" % (s.wd, i + 1))
                    s.stage(i, 100, "done (QC error)")
        # cross-page checks
        for fld, cid in (("_title", "title_unique"),):
            if cid in s.want:
                cnt = {}
                for r in out:
                    t = r["checks"].get(fld)
                    if t:
                        cnt.setdefault(t, []).append(r["url"])
                for r in out:
                    t = r["checks"].get(fld)
                    dup = [x for x in cnt.get(t, []) if x != r["url"]] if t else []
                    r["checks"][cid] = (
                        C.R("na", "no title")
                        if not t
                        else (
                            C.R("warn", "Same title as %d other page(s): %s" % (len(dup), dup[0]))
                            if dup
                            else C.R("pass", "unique")
                        )
                    )
        jsave(
            s.wd + "/results.json",
            {
                "wd": os.path.abspath(s.wd),
                "origin": s.d["origin"],
                "input": s.d["input"],
                "spec": s.spec,
                "want": s.want,
                "site": site,
                "pages": out,
                "started": s.P["started"],
                "finished": time.time(),
            },
        )
        s.P["phase"] = "building report"
        s.save()
        subprocess.run([sys.executable, os.path.join(ENGINE, "report.py"), s.wd], check=False)
        s.P.update(state="done", phase="done")
        s.save()


def stop(wd):
    pid, rid = open(wd + "/run.pid").read().split()
    try:
        os.killpg(int(pid), signal.SIGTERM)
    except Exception:
        try:
            os.kill(int(pid), signal.SIGTERM)
        except Exception:
            pass
    subprocess.run(["pkill", "-f", "getxeo-run=" + rid])
    subprocess.run(["pkill", "-f", "lh_" + rid])
    P = jload(wd + "/progress.json", {})
    P.update(state="cancelled", phase="cancelled by user")
    jsave(wd + "/progress.json", P)
    print("CANCELLED")


if __name__ == "__main__":
    wd = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "--stop":
        stop(wd)
    elif "--start" in sys.argv:
        # run in the background, in its own process group, so it can be polled and stopped
        a = [x for x in sys.argv[1:] if x != "--start"]
        subprocess.Popen(
            [sys.executable, os.path.abspath(__file__), *a],
            stdin=subprocess.DEVNULL,
            stdout=open(wd + "/run.log", "w"),
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        print("STARTED")
    else:
        try:
            Run(wd, sys.argv[2] if len(sys.argv) > 2 else "all").go()
        except Exception as e:
            P = jload(wd + "/progress.json", {})
            P.update(state="error", phase=str(e)[:300])
            jsave(wd + "/progress.json", P)
            raise

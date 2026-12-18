import sys, time
from common import *

# Compact progress view. full=1 lists every page (for a Page/canvas); default shows running + counts.
wd = sys.argv[1]
full = len(sys.argv) > 2
P = jload(wd + "/progress.json")
if not P:
    print("no run")
    sys.exit()
pg = P["pages"]
n = len(pg)
done = sum(1 for p in pg if p["pct"] >= 100)
el = time.time() - P["started"]
avg = sum(p["pct"] for p in pg) / max(1, n)
eta = el / avg * (100 - avg) / 60 if avg > 3 else None
bar = "#" * int(avg / 5) + "-" * (20 - int(avg / 5))
print(
    "STATE=%s | %s | [%s] %d%% | %d/%d pages done | %d min elapsed%s"
    % (
        P["state"],
        P.get("phase", ""),
        bar,
        avg,
        done,
        n,
        el / 60,
        " | ~%d min left" % max(1, round(eta)) if eta and P["state"] == "running" else "",
    )
)
rows = pg if full else [p for p in pg if 0 < p["pct"] < 100][:10]
if rows:
    print("| # | Page | Progress | Step |\n|---|---|---|---|")
    for p in rows:
        print("| %d | %s | %d%% | %s |" % (p["n"], p["url"].split("://", 1)[-1][:70], p["pct"], p["stage"]))

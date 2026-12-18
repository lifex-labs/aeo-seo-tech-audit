import sys, random, re
from common import *

LOW = UTIL
TYPES = {"home": "Home", "product": "Product", "blog": "Blog", "other": "Other"}


def pool(wd, sel="all"):
    d = jload(wd + "/discovery.json")
    L = d["sitemaps"]
    ix = range(len(L)) if sel in ("all", "", None) else [int(x) - 1 for x in re.split(r"[,\s]+", sel) if x]
    us = [d["origin"] + "/"] + [u for i in ix for u in L[i]["urls"]]
    seen = set()
    out = []
    for u in us:
        k = page_id(u)
        if k not in seen:
            seen.add(k)
            out.append(u)
    return d, out


def sample(us, n, seed=None):
    R = random.Random(seed)
    home = us[0]
    rest = us[1:]
    n = max(1, n) - 1
    by = {"product": [], "blog": [], "other": []}
    for u in rest:
        by[{"home": "other"}.get(classify(u), classify(u))].append(u)
    k = max(1, round(n * 0.2)) if n >= 3 else 0
    pick = R.sample(by["product"], min(k, len(by["product"]))) + R.sample(by["blog"], min(k, len(by["blog"])))
    low = [u for u in by["other"] if re.search(LOW, u, re.I)]
    R.shuffle(low)
    pick += low[:1]
    lowset = set(low)
    secs = {}
    for u in by["other"]:
        if u not in lowset:
            secs.setdefault(section(u), []).append(u)
    for v in secs.values():
        R.shuffle(v)
    ks = list(secs)
    R.shuffle(ks)
    while len(pick) < n and any(secs.values()):
        for s in ks:
            if secs[s] and len(pick) < n:
                pick.append(secs[s].pop())
    got = set(pick)
    left = [u for u in rest if u not in got]
    R.shuffle(left)
    return [home] + (pick + left)[:n]


def show(us):
    for i, u in enumerate(us, 1):
        print("%d. [%s] %s" % (i, TYPES[classify(u)], u))
    b = -(-len(us) // 5)
    print("PAGES=%d ETA_MIN=%d-%d" % (len(us), max(2, round(b * 0.5 + 1)), max(3, round(b * 1.5 + 2))))


def xlsx_make(wd, us):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Pages"
    ws.append(["#", "URL", "Section", "Type", "Select (Yes/No)"])
    for i, u in enumerate(us, 1):
        ws.append([i, u, section(u), TYPES[classify(u)], "Yes" if i == 1 else "No"])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F2A44")
        c.alignment = Alignment(vertical="center")
    for col, w in zip("ABCDE", (6, 90, 24, 10, 16)):
        ws.column_dimensions[col].width = w
    dv = DataValidation(type="list", formula1='"Yes,No"', allow_blank=False, showDropDown=False)
    dv.add("E2:E%d" % (len(us) + 1))
    ws.add_data_validation(dv)
    for r in range(2, len(us) + 2):
        ws.cell(r, 5).fill = PatternFill("solid", fgColor="FFF7E0")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:E%d" % (len(us) + 1)
    h = wb.create_sheet("How to use")
    [
        h.append([x])
        for x in [
            '1. In the Pages sheet, set "Select" to Yes for each page to audit (use the dropdown or filter by Section).',
            "2. Save the file (keep it as .xlsx) and attach it back in the chat.",
            "Tip: filter column C to pick whole sections quickly. The homepage is preselected.",
        ]
    ]
    h.column_dimensions["A"].width = 110
    p = wd + "/select-pages.xlsx"
    wb.save(p)
    print("XLSX=" + p + " ROWS=%d" % len(us))


def xlsx_parse(f):
    from openpyxl import load_workbook

    ws = load_workbook(f, data_only=True).worksheets[0]
    out = []
    hdr = [str(c.value or "").lower() for c in ws[1]]
    ui = next(i for i, h in enumerate(hdr) if "url" in h)
    si = next(i for i, h in enumerate(hdr) if "select" in h)
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[ui] and str(row[si] or "").strip().lower() in ("yes", "y", "x", "true", "1"):
            out.append(str(row[ui]).strip())
    return out


if __name__ == "__main__":
    wd, mode = sys.argv[1], sys.argv[2]
    a = sys.argv[3:]
    count = len(jload(wd + "/discovery.json")["sitemaps"])
    if mode == "sitemaps":
        # record the answer to the sitemap question: "all", or numbers such as 1,3
        sm = ",".join(a).strip().lower() or "all"
        numbers = [x for x in re.split(r"[,\s]+", sm) if x]
        if sm != "all" and not all(x.isdigit() and 1 <= int(x) <= count for x in numbers):
            print("NOT VALID: use all, or numbers from 1 to %d" % count)
            sys.exit(64)
        jsave(wd + "/sitemaps.json", sm)
        print("SITEMAPS=%s PAGES_AVAILABLE=%d" % (sm, len(pool(wd, sm)[1])))
        sys.exit()
    sm = jload(wd + "/sitemaps.json")
    if sm is None and count > 1:
        print(
            "SITEMAPS NOT CHOSEN: ask the sitemap question below and record the answer before choosing pages."
        )
        import cards

        cards.show(jload(wd + "/discovery.json"))
        sys.exit(5)
    d, us = pool(wd, sm or "all")
    o = d["origin"]
    if mode == "home":
        sel = [us[0]]
    elif mode == "all":
        sel = us
    elif mode == "sample":
        sel = sample(us, int(a[0]) if a else 25)
    elif mode == "xlsx-make":
        xlsx_make(wd, us)
        sys.exit()
    elif mode in ("xlsx-parse", "urls"):
        raw = (
            xlsx_parse(a[0])
            if mode == "xlsx-parse"
            else re.findall(
                r'(https?://[^\s,<>"]+|/[^\s,<>"]*)',
                open(a[0]).read() if os.path.isfile(a[0]) else " ".join(a),
            )
        )
        sel = []
        bad = []
        for u in raw:
            u = norm(urljoin(o + "/", u))
            (sel if same_site(u, o) else bad).append(u)
        sel = list(dict.fromkeys(sel))
        if bad:
            print("SKIPPED (other sites): " + ", ".join(bad[:10]))
        if not sel:
            print("NO PAGES SELECTED")
            sys.exit(3)
    jsave(wd + "/selection.json", {"mode": mode, "urls": sel})
    show(sel)

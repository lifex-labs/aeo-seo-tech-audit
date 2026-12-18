"""Builds the forms and popups, so every sitemap and area is a clickable option."""

import html
import json
import sys

from common import jload, urlparse

MAX_OPTIONS = 4  # most options one question can hold
MAX_QUESTIONS = 4  # most questions one popup can hold
CAPACITY = MAX_OPTIONS * MAX_QUESTIONS - 1  # one place is used by "All sitemaps"


def plural(n):
    return "%d page%s" % (n, "" if n == 1 else "s")


def names(sitemaps):
    """Short file names, or the path where two sitemaps share a file name."""
    paths = [urlparse(s["url"]).path.strip("/") or s["url"] for s in sitemaps]
    short = [p.rsplit("/", 1)[-1] for p in paths]
    return [s if short.count(s) == 1 else p for s, p in zip(short, paths)]


def sitemap_popup(discovery):
    """Return (popup, key), or (None, key) when there is nothing to choose."""
    sitemaps = discovery["sitemaps"]
    labels = names(sitemaps)
    key = [(i + 1, label) for i, label in enumerate(labels)]
    if len(sitemaps) < 2:
        return None, key
    order = sorted(range(len(sitemaps)), key=lambda i: -sitemaps[i]["count"])[:CAPACITY]
    options = [{"label": "All sitemaps (recommended)", "description": plural(discovery["total"])}]
    options += [{"label": labels[i], "description": plural(sitemaps[i]["count"])} for i in order]
    groups = [options[i : i + MAX_OPTIONS] for i in range(0, len(options), MAX_OPTIONS)]
    if len(groups[-1]) == 1:  # a question needs at least 2 options
        groups[-1].insert(0, groups[-2].pop())
    questions = []
    for n, group in enumerate(groups):
        text = "Which sitemaps should I use?" if n == 0 else "Any of these sitemaps too?"
        if len(groups) > 1:
            text += " (%d of %d)" % (n + 1, len(groups))
        questions.append({"header": "Sitemaps", "question": text, "multiSelect": True, "options": group})
    return {"questions": questions}, key


def form(title, question, name, options):
    """One form that lists every option. The app draws it and sends back the chosen values."""
    esc = html.escape  # names come from the audited site, so never trust them as HTML
    rows = "".join(
        '<button type="button" class="elicit-pill" data-value="%s" style="width:100%%;display:flex;'
        'justify-content:space-between;gap:16px;border-radius:8px;padding:10px 14px;text-align:left">'
        '<span style="overflow-wrap:anywhere">%s</span>'
        '<span style="color:var(--text-secondary);white-space:nowrap">%s</span></button>'
        % (esc(value), esc(label), esc(note))
        for value, label, note in options
    )
    return (
        '<form class="elicit"><div class="elicit-header" data-icon><span>%s</span></div>'
        '<div class="elicit-body"><div class="elicit-group"><label class="elicit-question">%s</label>'
        '<div class="elicit-pills" data-name="%s" data-multi="true">%s</div></div></div>'
        '<div class="elicit-footer"><button type="button" class="elicit-skip">Skip</button>'
        '<button type="button" class="elicit-submit">Continue</button></div></form>'
    ) % (esc(title), esc(question), name, rows)


def sitemap_form(discovery):
    sitemaps = discovery["sitemaps"]
    order = sorted(zip(names(sitemaps), sitemaps), key=lambda x: -x[1]["count"])
    options = [("All sitemaps", "All sitemaps (recommended)", plural(discovery["total"]))]
    options += [(label, label, plural(s["count"])) for label, s in order]
    return form("Sitemap details", "Which sitemaps should I use? Choose one or more.", "sitemaps", options)


def areas_form():
    import checks

    count = lambda i: sum(c["sec"] == i for c in checks.CHECKS)
    options = [(n, n, "%d checks" % count(i)) for i, n in enumerate(checks.SECTIONS)]
    return form("Check details", "Which areas should I check? Choose one or more.", "areas", options)


def show(discovery):
    popup, key = sitemap_popup(discovery)
    if not popup:
        print("SITEMAP POPUP: not needed, there is only one source of pages.")
        return
    print("NEXT STEP: ask for the sitemaps now, on their own, before asking about pages or checks.")
    print("If this app can show an inline HTML form, show SITEMAP_FORM. Use SITEMAP_POPUP only if it cannot.")
    print("SITEMAP_FORM=" + sitemap_form(discovery))
    print("SITEMAP_POPUP=" + json.dumps(popup, ensure_ascii=False))
    print("SITEMAP_NUMBERS=" + ", ".join("%d=%s" % k for k in key))
    if len(key) > CAPACITY:
        print(
            "The popup holds the %d largest of %d sitemaps. List all of them, numbered, in the message above it."
            % (CAPACITY, len(key))
        )


if __name__ == "__main__":
    if sys.argv[1] == "areas":
        print("AREAS_FORM=" + areas_form())
    else:
        show(jload(sys.argv[1] + "/discovery.json"))

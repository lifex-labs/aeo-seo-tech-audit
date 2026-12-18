"""Builds the sitemap popup, so every sitemap is a clickable option."""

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


def show(discovery):
    popup, key = sitemap_popup(discovery)
    if not popup:
        print("SITEMAP POPUP: not needed, there is only one source of pages.")
        return
    print("NEXT STEP: show this popup now, on its own, before asking about pages or checks.")
    print("SITEMAP_POPUP=" + json.dumps(popup, ensure_ascii=False))
    print("SITEMAP_NUMBERS=" + ", ".join("%d=%s" % k for k in key))
    if len(key) > CAPACITY:
        print(
            "The popup holds the %d largest of %d sitemaps. List all of them, numbered, in the message above it."
            % (CAPACITY, len(key))
        )


if __name__ == "__main__":
    show(jload(sys.argv[1] + "/discovery.json"))

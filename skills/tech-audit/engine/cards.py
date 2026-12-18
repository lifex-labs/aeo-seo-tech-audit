"""Builds the numbered lists for choosing sitemaps and areas."""

import sys

from common import jload, urlparse


def plural(n):
    return "%d page%s" % (n, "" if n == 1 else "s")


def names(sitemaps):
    """Short file names, or the path where two sitemaps share a file name."""
    paths = [urlparse(s["url"]).path.strip("/") or s["url"] for s in sitemaps]
    short = [p.rsplit("/", 1)[-1] for p in paths]
    return [s if short.count(s) == 1 else p for s, p in zip(short, paths)]


def sitemap_list(discovery):
    """Every sitemap with the number that `pick` expects. Keep them in order: chat apps renumber lists."""
    sitemaps = discovery["sitemaps"]
    return [
        "%d. %s - %s" % (i + 1, label, plural(s["count"]))
        for i, (label, s) in enumerate(zip(names(sitemaps), sitemaps))
    ]


def areas_list():
    import checks

    count = lambda i: sum(c["sec"] == i for c in checks.CHECKS)
    return ["%d. %s - %d checks" % (i + 1, n, count(i)) for i, n in enumerate(checks.SECTIONS)]


def show(discovery):
    if len(discovery["sitemaps"]) < 2:
        print("SITEMAP QUESTION: not needed, there is only one source of pages.")
        return
    print("NEXT STEP: ask for the sitemaps now, on their own, before asking about pages or checks.")
    print("Show all of SITEMAP_LIST. The user replies with one or more numbers, or all.")
    print("SITEMAP_LIST=")
    print("\n".join(sitemap_list(discovery)))
    print("\nAll sitemaps together (recommended): " + plural(discovery["total"]))


if __name__ == "__main__":
    if sys.argv[1] == "areas":
        print("AREAS_LIST=")
        print("\n".join(areas_list()))
    else:
        show(jload(sys.argv[1] + "/discovery.json"))

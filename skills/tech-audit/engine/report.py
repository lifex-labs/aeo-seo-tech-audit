import sys, os, html, time, datetime, glob, subprocess, re
from common import *
import checks as C

E = html.escape
BT = chr(96)
V = {"pass": 1, "warn": 0.5, "fail": 0}


def score(items):
    w = [(3 if C.BYID[k]["crit"] else 1, V[v["s"]]) for k, v in items if k in C.BYID and v["s"] in V]
    return round(100 * sum(a * b for a, b in w) / sum(a for a, _ in w)) if w else None


def build(wd):
    R = jload(wd + "/results.json")
    site = R["site"]
    pages = [p for p in R["pages"] if p]
    pitems = lambda p: [(k, v) for k, v in p["checks"].items() if not k.startswith("_")]
    ps = [score(pitems(p)) for p in pages]
    ss = score(site.items())
    pv = [x for x in ps if x is not None]
    avg = round(sum(pv) / len(pv)) if pv else None
    overall = (
        round(0.3 * ss + 0.7 * avg) if ss is not None and avg is not None else ss if avg is None else avg
    )
    allr = list(site.items()) + [kv for p in pages for kv in pitems(p)]
    cnt = {s: sum(1 for _, v in allr if v["s"] == s) for s in ("pass", "warn", "fail")}
    secs = []
    for i, n in enumerate(C.SECTIONS):
        it = [(k, v) for k, v in allr if k in C.BYID and C.BYID[k]["sec"] == i]
        if any(v["s"] in V for _, v in it):
            secs.append(
                (n, score(it), sum(v["s"] == "fail" for _, v in it), sum(v["s"] == "warn" for _, v in it))
            )
    iss = {}
    for url, it in [("(site-wide)", site.items())] + [(p["url"], pitems(p)) for p in pages]:
        for k, v in it:
            if v["s"] in ("fail", "warn") and k in C.BYID:
                x = iss.setdefault(k, {"id": k, "fail": 0, "warn": 0, "urls": []})
                x[v["s"]] += 1
                x["urls"].append((url, v["e"], v["s"]))
    for x in iss.values():
        c = C.BYID[x["id"]]
        x["pri"] = 0 if c["crit"] and x["fail"] else 1 if x["fail"] else 2
        x["c"] = c
    iss = sorted(iss.values(), key=lambda x: (x["pri"], -(x["fail"] + x["warn"])))
    return dict(
        R=R,
        site=site,
        pages=pages,
        ps=ps,
        ss=ss,
        overall=overall,
        cnt=cnt,
        secs=secs,
        iss=iss,
        date=datetime.date.today().strftime("%d %b %Y"),
        host=host(R["origin"]),
    )


def fonts():
    css = ""
    for fam, pat in (("Lora", "Lora*.ttf"), ("Inter", "Inter*.ttf"), ("Poppins", "Poppins-*.ttf")):
        for f in sorted(glob.glob(ENGINE + "/fonts/" + pat)):
            m = re.search(r"-(Regular|Medium|SemiBold|Bold|Light)\.ttf", f)
            w = {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}.get(
                m.group(1) if m else "", "100 900"
            )
            css += "@font-face{font-family:'%s';src:url('file://%s');font-weight:%s}" % (fam, f, w)
    return css


def logo():
    f = ENGINE + "/assets/logo.svg"
    if os.path.exists(f):
        t = re.sub(r"<\?xml[^>]*\?>|<!DOCTYPE[^>]*>", "", open(f).read()).strip()
        m = re.search(r"<svg\b[^>]*>", t)
        if m:
            t = (
                t[: m.start()]
                + re.sub(r'\s(width|height|style|class)="[^"]*"', "", m.group(0))
                + t[m.end() :]
            )
        # scope internal ids so a mask/clipPath never collides with page art
        t = re.sub(r'\bid="([^"]+)"', lambda x: 'id="gxlogo-' + x.group(1) + '"', t)
        t = re.sub(r'url\(#([^)"\s]+)\)', lambda x: "url(#gxlogo-" + x.group(1) + ")", t)
        return re.sub(r'(href="#)([^"]+)"', lambda x: x.group(1) + "gxlogo-" + x.group(2) + '"', t)

    return '<svg xmlns="http://www.w3.org/2000/svg" width="150" height="36" viewBox="0 0 150 36"><text x="0" y="27" font-family="Poppins" font-weight="600" font-size="26" fill="#1F2A44">Get<tspan fill="#E4572E">XEO</tspan></text></svg>'


PASS_C, WARN_C, FAIL_C = "#5E6B45", "#9A6A1E", "#B0492F"


def rating(s):
    # same thresholds as col(): >=85 good, >=60 average, else poor
    return ("good", "Good") if s >= 85 else ("average", "Average") if s >= 60 else ("poor", "Poor")


def col(s):
    return PASS_C if s is not None and s >= 85 else "#B8862F" if s is not None and s >= 60 else FAIL_C


def ring(s):
    s = s or 0
    c = 2 * 3.1416 * 22
    return (
        '<svg width="64" height="64" viewBox="0 0 58 58"><circle cx="29" cy="29" r="22" fill="none" stroke="#E8E6DC" stroke-width="6"/><circle cx="29" cy="29" r="22" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round" stroke-dasharray="%.1f %.1f" transform="rotate(-90 29 29)"/><text x="29" y="34" text-anchor="middle" font-family="Lora" font-weight="600" font-size="13" fill="#141413">%d</text></svg>'
        % (col(s), c * s / 100, c, s)
    )


def pill(s):
    return '<span class="pill %s">%s</span>' % (s, {"na": "n/a"}.get(s, s))


CSS = """@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font-family:Inter,sans-serif;color:#141413;background:#FAF9F5;font-size:9.5pt;line-height:1.45;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pg{width:210mm;height:297mm;padding:29.75mm 16mm 21.5mm;position:relative;page-break-after:always;overflow:hidden;background:#FAF9F5}.pg:last-child{page-break-after:auto}
h1,h2,h3{font-family:Lora,serif;font-weight:600;margin:0}
.hd{position:absolute;top:14.5mm;left:16mm;right:16mm}.hd .row{display:flex;justify-content:space-between;align-items:center;height:7mm}
.hd .lg{height:6.5mm;line-height:0}.hd .lg svg{height:6.5mm;width:auto;display:block}
.pnum{font-family:Poppins;font-size:7.5pt;letter-spacing:.16em;color:#141413;font-weight:500;white-space:nowrap}
.ptype{font-family:Poppins;font-size:8pt;letter-spacing:.18em;text-transform:uppercase;color:#D97757;font-weight:500;margin-top:2.5mm;white-space:nowrap}
.pdesc{font-family:Poppins;font-size:7.5pt;color:#8A887F;margin-top:.8mm;white-space:nowrap;overflow:hidden}
.foot{position:absolute;bottom:11.5mm;left:16mm;right:16mm;font-family:Poppins;font-size:7pt;letter-spacing:.12em;text-transform:uppercase;color:#8A887F;display:flex;justify-content:space-between}
.pt{margin:0 0 6mm}.pg.sum .pt{margin-bottom:3mm}.pg.sum td{padding-top:1.35mm;padding-bottom:1.35mm}.pt h1{font-size:20pt;line-height:1.2;font-weight:600;white-space:nowrap;overflow:hidden}.pt h1.u{white-space:normal;overflow:visible;overflow-wrap:normal;word-break:normal}.pt .ptd{font-size:9.5pt;line-height:1.45;color:#8A887F;margin-top:1.2mm;white-space:nowrap;overflow:hidden}
.sec{margin-top:9mm}.sec.first{margin-top:0}
.sh{font-family:Lora,serif;font-weight:600;font-size:12.5pt;margin:0 0 .6mm}
.sd{font-family:Poppins;font-size:7.5pt;color:#8A887F;margin:0 0 2.5mm;white-space:nowrap}
.lbl,.note,th,.pill,.chip{font-family:Poppins,sans-serif}
.note{font-size:7.5pt;color:#8A887F}.lbl{font-size:7pt;color:#6E6C64;text-transform:uppercase;letter-spacing:.06em;white-space:nowrap}
.cards{display:flex;gap:2.2mm;margin:0 0 2mm;align-items:stretch}.card{flex:1 1 0;width:0;min-width:0;border:1px solid #E8E6DC;border-top:1.1mm solid #D97757;border-radius:2.4mm;padding:3.6mm 3.6mm;background:#F6F1E6;box-shadow:0 .5mm 1.4mm rgba(20,20,19,.07)}.card.oc{display:flex;gap:1.8mm;align-items:center}.card.oc .lbl{font-size:6pt;letter-spacing:.02em}.card.oc svg{flex:none}.card.oc .note{font-size:6.8pt;line-height:1.35;white-space:nowrap}.card .big{font-family:Lora;font-size:24pt;font-weight:600;line-height:1.1;margin-top:1mm}
table{width:100%;border-collapse:collapse}table.sw td:first-child,table.sw th:first-child{white-space:nowrap;width:1%}table.sw td:nth-child(2){white-space:nowrap;width:1%}th{font-size:7.5pt;font-weight:500;text-transform:uppercase;letter-spacing:.06em;color:#6E6C64;text-align:left;padding:2mm 2mm;border-bottom:1px solid #D9D7CC}
td{padding:1.8mm 2mm;border-bottom:1px solid #E8E6DC;vertical-align:top}tr{page-break-inside:avoid}td.e{color:#3D3D3A;font-size:8.5pt;word-break:break-word}
.pill{display:inline-block;font-size:7pt;font-weight:600;border-radius:9px;padding:.4mm 2.2mm;text-transform:uppercase;letter-spacing:.05em;white-space:nowrap}
.pass{background:#E3E5D6;color:#4F5C39}.warn{background:#F3E6CC;color:#8A5E14}.fail{background:#F4DDD3;color:#A3412A}.na,.info{background:#E8E6DC;color:#6E6C64}
.crit{font-family:Poppins;font-size:6.5pt;color:#A3412A;border:1px solid #E3B9A8;border-radius:8px;padding:0 1.5mm;margin-left:1.5mm;white-space:nowrap}
.bar{height:.9mm;background:#E8E6DC;border-radius:.5mm;width:40mm;display:inline-block;vertical-align:middle;margin-right:2mm}.bar i{display:block;height:100%;border-radius:.5mm}
.chips{display:flex;flex-wrap:wrap;gap:1.5mm}.chip{font-size:7pt;background:#E6E8DA;color:#4F5C39;border-radius:8px;padding:.5mm 2mm}
.url{font-family:Lora;font-size:14pt;font-weight:600;word-break:break-all;margin:0 0 1mm}.mx{display:flex;gap:2mm;margin:0;align-items:stretch}.mx .card{padding:2.6mm 3mm}.mx .big{font-size:15pt}
.ovrow{display:flex;align-items:center;gap:6mm}.ovd{display:flex;flex-direction:column;align-items:center;gap:1mm;flex:none}.ovd .lbl{text-align:center;line-height:1.3}.ovrow table{flex:1}
table.ovt td{padding:2.4mm 2mm;vertical-align:middle}table.ovt .big{font-family:Lora;font-size:20pt;font-weight:600;line-height:1}table.ovt .sub{font-family:Poppins;font-size:7.5pt;color:#6E6C64;margin-left:2mm;white-space:nowrap}
.lhrow{display:flex;align-items:center;gap:8mm}.lhrow table{flex:1}.lhd{display:flex;flex-direction:column;align-items:center;gap:1mm;flex:none;width:26mm}.lhd.left{align-items:flex-start}
table.lht th,table.lht td{width:16.66%}table.lht td{vertical-align:middle}table.lht td.v{font-family:Lora;font-weight:600;font-size:14pt;padding-top:2.2mm;padding-bottom:1mm;border-bottom:none}table.lht tr.th2 td{font-family:Poppins;font-size:7pt;color:#8A887F;padding-top:0;white-space:nowrap}
table.ut td{vertical-align:middle;padding-top:.8mm;padding-bottom:.8mm;line-height:1.35}table.ut th{padding-top:1.4mm;padding-bottom:1.4mm}table.ut td.n{font-family:Poppins;font-size:8pt;color:#6E6C64;width:9mm}table.ut td.u{font-size:7.5pt;overflow-wrap:anywhere}table.ut td.t{font-family:Poppins;font-size:8pt;color:#3D3D3A;white-space:nowrap;width:22mm}table.ut td.s{font-family:Lora;font-weight:600;font-size:10.5pt;text-align:right;width:18mm;white-space:nowrap}table.ut th.s{text-align:right}table.ut td.r,table.ut th.r{width:24mm;white-space:nowrap;text-align:left;padding-left:5mm}.rate{display:inline-block;font-family:Poppins;font-size:7pt;font-weight:600;border-radius:9px;padding:.4mm 2.2mm;text-transform:uppercase;letter-spacing:.05em;white-space:nowrap}.rate.good{background:#E3E5D6;color:#4F5C39}.rate.average{background:#F3E6CC;color:#8A5E14}.rate.poor{background:#F4DDD3;color:#A3412A}
.tight .sec{margin-top:6.5mm}.tight .pt{margin-bottom:4.5mm}.tight2 .sec{margin-top:5mm}.tight2 td{padding-top:1.35mm;padding-bottom:1.35mm}.tight2 .chips{gap:1.2mm}.tight2 .chip{padding-top:.3mm;padding-bottom:.3mm}
.cream{background:#F0EEE6}
.cover .lg{position:absolute;top:18mm;left:18mm;height:6.5mm;line-height:0}.cover .lg svg{height:6.5mm;width:auto;display:block}
.cover .art{position:absolute;right:0;top:0}.cover .ctype{position:absolute;top:27mm;left:18mm}
.cover .mid{position:absolute;bottom:61mm;left:18mm;right:18mm}
.cover .eyebrow{font-family:Poppins;font-size:10.25pt;line-height:1.5;letter-spacing:.22em;text-transform:uppercase;color:#CC785C;font-weight:500;margin:0 0 14.2mm}.cover .eyebrow span{display:block;white-space:nowrap}
.cover h1{font-size:36pt;line-height:1.12;white-space:nowrap;font-weight:500}.cover h1.dom{color:#D97757}
.cover .desc{font-family:Poppins;font-size:15pt;line-height:1.55;color:#3D3D3A;margin-top:5mm;font-weight:400}
.cover .desc span{display:block;white-space:nowrap}
.meta{position:absolute;bottom:29mm;left:18mm;right:18mm;display:flex;gap:10mm;border-top:1px solid #D9D7CC;padding-top:6mm}.meta div{flex:1}.meta b{display:block;font-family:Lora;font-size:12.5pt;font-weight:600;margin-top:1mm;overflow-wrap:break-word}.meta b.sm{font-size:10pt}.meta small{display:block;font-family:Poppins;font-size:7.5pt;color:#6E6C64;margin-top:.5mm}
"""
FITJS = """<script>
function fitW(el,max){let s=max;el.style.fontSize=s+'px';while(el.scrollWidth>el.clientWidth+1&&s>8){s-=0.5;el.style.fontSize=s+'px'}}
// Continue a page that is too long on extra pages, so no finding is ever cut off.
function paginate(pg,limit){
 const low=(el,p)=>el.getBoundingClientRect().bottom-p.getBoundingClientRect().top;
 const mark=h=>{if(h&&!h.textContent.endsWith('(continued)'))h.append(' (continued)')};
 for(let guard=0;guard<50;guard++){
  const secs=[...pg.querySelectorAll(':scope > .sec')];
  const i=secs.findIndex(s=>low(s,pg)>limit);
  if(i<0)return;
  const next=pg.cloneNode(true);next.querySelectorAll(':scope > .sec').forEach(s=>s.remove());mark(next.querySelector('.pt h1'));
  const moved=secs.slice(i+1);
  const cross=secs[i],rows=[...cross.querySelectorAll('tr')].slice(1),chips=[...cross.querySelectorAll('.chip')];
  const parts=rows.length?rows:chips,over=parts.filter(x=>low(x,pg)>limit);
  if(over.length&&over.length<parts.length){
   const keep=parts.length-over.length,copy=cross.cloneNode(true);
   const cp=rows.length?[...copy.querySelectorAll('tr')].slice(1):[...copy.querySelectorAll('.chip')];
   cp.slice(0,keep).forEach(x=>x.remove());over.forEach(x=>x.remove());mark(copy.querySelector('.sh'));moved.unshift(copy);
  }else if(i>0)moved.unshift(cross);
  else if(!moved.length)return;
  const foot=next.querySelector('.foot');moved.forEach((s,n)=>{s.classList.toggle('first',n===0);foot.before(s)});
  pg.after(next);pg=next;
 }
}
document.fonts.ready.then(()=>{
 document.querySelectorAll('.cover h1').forEach(e=>fitW(e,48));
 const d=document.querySelector('.cover .desc');if(d){let s=20;d.style.fontSize=s+'px';const sp=[...d.children];while(sp.some(x=>x.scrollWidth>x.clientWidth+1)&&s>9){s-=0.5;d.style.fontSize=s+'px'}}
 document.querySelectorAll('.pdesc,.sd,.ptd').forEach(e=>fitW(e,e.classList.contains('ptd')?12.67:10));
 // keep >=4.5mm clear space above the footer: tighten section spacing, then table/chip spacing, only on pages that need it
 document.querySelectorAll('section.pg').forEach(pg=>{const f=pg.querySelector('.foot');if(!f)return;const lim=f.getBoundingClientRect().top-17;
  const low=()=>{let m=0;for(const e of pg.querySelectorAll('.sec, .sec *')){if(e.closest('svg'))continue;const r=e.getBoundingClientRect();if(r.height>0&&r.bottom>m)m=r.bottom}return m};
  if(low()<=lim)return;pg.classList.add('tight');
  if(low()<=lim)return;pg.classList.add('tight2');
  if(low()<=lim)return;pg.classList.remove('tight','tight2');paginate(pg,lim-pg.getBoundingClientRect().top);});
 // number the pages again, because long pages may have been split
 const all=[...document.querySelectorAll('section.pg')];
 all.forEach((p,i)=>{const n=p.querySelector('.pnum');if(n)n.textContent='PAGE '+(i+1)+' / '+all.length});
});
</script>"""
TYPES = {"home": "Home", "product": "Product", "blog": "Blog", "other": "Other"}
UDESC = {
    "home": "Home page results for technical SEO and AI answer visibility.",
    "product": "Product page results for technical SEO and AI visibility.",
    "blog": "Blog page results for technical SEO and AI answer visibility.",
    "util": "Legal or utility page results for technical SEO and AI visibility.",
    "other": "Other page results for technical SEO and AI answer visibility.",
}
PDESC = {
    "home": "Homepage results for technical SEO and AI answer visibility checks.",
    "product": "Product page results for technical SEO and AI answer visibility.",
    "blog": "Blog page results for technical SEO and AI answer visibility.",
    "other": "Page results for technical SEO and AI answer engine visibility.",
}


def hdr(num, N, logo_html):
    return (
        '<div class="hd"><div class="row"><div class="lg">%s</div><div class="pnum">PAGE %d / %d</div></div></div>'
        % (logo_html, num, N)
    )


def ulines(u, cap=80):
    # estimate how many lines a URL takes in the Pages audited URL column (breaks allowed after / and -)
    import re as _re

    toks = [t for t in _re.split(r"(?<=[/-])", u) if t]
    lines = 1
    cur = 0
    for t in toks:
        if cur and cur + len(t) > cap:
            lines += 1 + (len(t) - 1) // cap
            cur = len(t) % cap or cap
        else:
            cur += len(t)
            if cur > cap:
                lines += (cur - 1) // cap
                cur = (cur - 1) % cap + 1
    return lines


def ubreak(u):
    # allow breaks after / and - (but not inside the scheme's //), never mid-word
    t = E(u)
    i = t.find("//")
    head, rest = (t[: i + 2], t[i + 2 :]) if i >= 0 else ("", t)
    return head + re.sub(r"([/\-])(?!$)", lambda m: m.group(1) + "<wbr>", rest)


def ptitle(title, desc, url=False):
    return '<div class="pt"><h1%s>%s</h1><div class="ptd">%s</div></div>' % (
        ' class="u"' if url else "",
        ubreak(title) if url else E(title),
        E(desc),
    )


def domain(origin):
    from urllib.parse import urlparse

    d = urlparse(origin if "//" in origin else "//" + origin).netloc.lower().split("@")[-1]
    return d[4:] if d.startswith("www.") else d


def sec(title, desc, body, first=False):
    return '<div class="sec%s"><div class="sh">%s</div><p class="sd">%s</p>%s</div>' % (
        " first" if first else "",
        E(title),
        E(desc),
        body,
    )


def cover_art():
    # round 4: minimalist golden-ratio construction (golden rectangle of Fibonacci squares, continuous golden spiral, tonal planes, drafting extension lines)
    return '<svg class="art" width="210mm" height="164.5mm" viewBox="0 0 600 470" xmlns="http://www.w3.org/2000/svg"><defs><clipPath id="cb"><rect x="0" y="0" width="600" height="470"/></clipPath></defs><g clip-path="url(#cb)"><line x1="221.0" y1="0" x2="221.0" y2="391.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="357.0" y1="0" x2="357.0" y2="391.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="408.0" y1="0" x2="408.0" y2="391.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="425.0" y1="0" x2="425.0" y2="391.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="442.0" y1="0" x2="442.0" y2="391.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="578.0" y1="0" x2="578.0" y2="391.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="181.0" y1="221.0" x2="600" y2="221.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="181.0" y1="255.0" x2="600" y2="255.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="181.0" y1="272.0" x2="600" y2="272.0" stroke="#141413" stroke-width=".4" opacity=".16"/><line x1="181.0" y1="357.0" x2="600" y2="357.0" stroke="#141413" stroke-width=".4" opacity=".16"/><rect x="221.0" y="0.0" width="357.0" height="221.0" fill="none" stroke="#141413" stroke-width=".55" opacity=".38"/><rect x="357.0" y="0.0" width="221.0" height="221.0" fill="none" stroke="#141413" stroke-width=".45" opacity=".30"/><rect x="442.0" y="221.0" width="136.0" height="136.0" fill="none" stroke="#141413" stroke-width=".45" opacity=".30"/><rect x="357.0" y="272.0" width="85.0" height="85.0" fill="none" stroke="#141413" stroke-width=".45" opacity=".30"/><rect x="357.0" y="221.0" width="51.0" height="51.0" fill="none" stroke="#141413" stroke-width=".45" opacity=".30"/><rect x="408.0" y="221.0" width="34.0" height="34.0" fill="none" stroke="#141413" stroke-width=".45" opacity=".30"/><rect x="408.0" y="255.0" width="17.0" height="17.0" fill="none" stroke="#141413" stroke-width=".45" opacity=".30"/><rect x="425.0" y="255.0" width="17.0" height="17.0" fill="none" stroke="#141413" stroke-width=".45" opacity=".30"/><rect x="357.0" y="0.0" width="221.0" height="221.0" fill="#E8E6DC" opacity=".6"/><path d="M578.0,221.0 L578.0,357.0 A136.0,136.0 0 0 0 442.0,221.0 Z" fill="#D97757" opacity=".9"/><path d="M442.0,357.0 L442.0,272.0 A85.0,85.0 0 0 1 357.0,357.0 Z" fill="#DDE0CF" opacity=".95"/><rect x="357.0" y="221.0" width="51.0" height="51.0" fill="#E8E6DC" opacity=".9"/><path d="M578.00,0.00 A221.00,221.00 0 0 0 357.00,221.00" fill="none" stroke="#B5533A" stroke-width="1.4" opacity="0.90" stroke-linecap="round"/><path d="M442.00,221.00 A136.00,136.00 0 0 1 578.00,357.00" fill="none" stroke="#141413" stroke-width="1.0" opacity="0.75" stroke-linecap="round"/><path d="M442.00,357.00 A85.00,85.00 0 0 1 357.00,272.00" fill="none" stroke="#141413" stroke-width="0.9" opacity="0.75" stroke-linecap="round"/><path d="M357.00,272.00 A51.00,51.00 0 0 1 408.00,221.00" fill="none" stroke="#141413" stroke-width="0.8" opacity="0.75" stroke-linecap="round"/><path d="M408.00,221.00 A34.00,34.00 0 0 1 442.00,255.00" fill="none" stroke="#141413" stroke-width="0.8" opacity="0.75" stroke-linecap="round"/><circle cx="425.00" cy="255.00" r="2.2" fill="#141413"/></g></svg>'


def close_art():
    o = ['<svg class="art" width="210mm" height="90mm" viewBox="0 0 600 250">']
    for i in range(16):
        o.append(
            '<path d="M0 %d Q 300 %d 600 %d" fill="none" stroke="%s" stroke-width=".6" opacity="%.2f"/>'
            % (150 + i * 7, 40 + i * 7, 170 + i * 7, "#CC785C" if i % 5 == 0 else "#141413", 0.32 - i * 0.016)
        )
    o.append("</svg>")
    return "".join(o)


def html_report(b):
    R = b["R"]
    h = b["host"]
    LG = logo()
    foot = (
        lambda: '<div class="foot"><span>GetXEO AEO &amp; SEO Tech Audit</span><span>Purely for illustrative purposes</span></div>'
    )
    pgN = len(b["pages"])
    nchk = len([c for c in C.CHECKS if c["id"] in R["want"]])
    scope = {"all": "All checks", "critical": "Critical checks only"}.get(R["spec"], "Selected sections")
    st = b["site"]
    sm = jload(R.get("wd", "") + "/discovery.json", {}) or {}
    LU = 25
    LROWS = [
        (i, p["url"], TYPES.get((p.get("meta") or {}).get("kind") or classify(p["url"]), "Other"), sc)
        for i, (p, sc) in enumerate(zip(b["pages"], b["ps"]), 1)
    ]
    LC = []
    cur = []
    lines = 0
    for r_ in LROWS:
        ln = ulines(r_[1])  # estimated lines this URL takes in the URL column
        if cur and (len(cur) >= LU or lines + ln > LU + 5):
            LC.append(cur)
            cur = []
            lines = 0
        cur.append(r_)
        lines += ln
    LC.append(cur)
    nL = len(LC)
    N = 1 + 1 + (1 if st else 0) + nL + pgN + 1
    pn = [0]

    def nxt():
        pn[0] += 1
        return pn[0]

    o = ['<!doctype html><html><head><meta charset="utf-8"><style>', fonts(), CSS, "</style></head><body>"]
    grid = (
        '<div class="meta"><div><span class="lbl">Date</span><b>%s</b></div><div><span class="lbl">Pages audited</span><b>%d</b></div><div><span class="lbl">Checks</span><b>%d</b><small>%s</small></div></div>'
        % (b["date"], pgN, nchk, scope)
    )

    def bookend(first):
        return (
            '<section class="pg cover cream">%s<div class="lg">%s</div><div class="mid"><div class="eyebrow"><span>GETXEO REPORT</span><span>AEO &amp; SEO TECH AUDIT</span></div><h1 class="dom">%s</h1><h1 class="l2">AEO &amp; SEO tech audit</h1><div class="desc"><span>GetXEO – Frontier AI platform for AEO, GEO &amp; SEO</span><span>to Rank #1 in ChatGPT, Claude, Gemini, Google</span></div></div>%s%s</section>'
            % (cover_art(), LG, E(domain(R["origin"])) if first else "End of results", grid, foot())
        )

    o.append(bookend(True))
    nxt()
    c = b["cnt"]
    o.append(
        '<section class="pg sum">'
        + hdr(nxt(), N, LG)
        + ptitle("Summary", "Overall scores, check counts and the top issues to fix.")
    )
    avg = round(sum(x for x in b["ps"] if x) / max(1, len([x for x in b["ps"] if x])))
    cards = (
        '<div class="ovrow"><div class="ovd">%s</div><table class="ovt"><tr><th>Overall score</th><th>Pages audited</th><th>Passed</th><th>Warnings</th><th>Failed</th></tr><tr><td><span class="big" style="color:%s">%s</span><span class="sub">/ 100 · site-wide %s · pages avg %s</span></td><td><span class="big">%d</span></td><td><span class="big" style="color:%s">%d</span></td><td><span class="big" style="color:%s">%d</span></td><td><span class="big" style="color:%s">%d</span></td></tr></table></div>'
        % (
            ring(b["overall"]),
            col(b["overall"]),
            b["overall"],
            b["ss"],
            avg,
            pgN,
            PASS_C,
            c["pass"],
            WARN_C,
            c["warn"],
            FAIL_C,
            c["fail"],
        )
    )
    o.append(
        sec(
            "Overall results",
            "Headline score and totals for all checks.",
            cards
            + '<p class="note">Scores weight critical checks 3x. Pass = 1, warning = ½, fail = 0. Speed numbers are Lighthouse lab results (simulated mobile) and can differ from Google field data.</p>',
            True,
        )
    )
    o.append(
        sec(
            "Scores by area",
            "Score, fails and warnings for each area.",
            "<table><tr><th>Area</th><th>Score</th><th>Fails</th><th>Warnings</th></tr>"
            + "".join(
                '<tr><td>%s</td><td><span class="bar"><i style="width:%d%%;background:%s"></i></span>%s</td><td>%d</td><td>%d</td></tr>'
                % (E(n), s or 0, col(s), s, f, w)
                for n, s, f, w in b["secs"]
            )
            + "</table>",
        )
    )
    top = b["iss"][:10]
    o.append(
        sec(
            "Top issues to fix",
            "The most frequent failures and warnings across audited pages.",
            (
                (
                    '<table><tr><th style="width:9mm">#</th><th>Issue</th><th>Priority</th><th>Pages</th></tr>'
                    + "".join(
                        "<tr><td>%d</td><td>%s%s</td><td>%s</td><td>%s</td></tr>"
                        % (
                            i,
                            E(x["c"]["name"]),
                            '<span class="crit">critical</span>' if x["c"]["crit"] else "",
                            pill("fail" if x["fail"] else "warn"),
                            (
                                "site-wide"
                                if x["urls"][0][0] == "(site-wide)"
                                else "%d of %d" % (x["fail"] + x["warn"], pgN)
                            ),
                        )
                        for i, x in enumerate(top, 1)
                    )
                    + "</table>"
                )
                if top
                else "<p>No failed or warning checks.</p>"
            ),
        )
    )
    o.append(foot() + "</section>")

    def listpages():
        for k, chunk in enumerate(LC):
            rng = "URLs %d\u2013%d of %d" % (chunk[0][0], chunk[-1][0], pgN) if chunk else "No pages"
            ttl = "Pages audited" + (" (continued)" if k else "")
            o.append(
                '<section class="pg">'
                + hdr(nxt(), N, LG)
                + ptitle(ttl, "Complete list of scanned pages and their overall audit scores.")
            )
            tb = (
                '<table class="ut"><tr><th class="n">#</th><th>URL</th><th>Type</th><th class="s">Score</th><th class="r">Rating</th></tr>'
                + "".join(
                    '<tr><td class="n">%d</td><td class="u">%s</td><td class="t">%s</td><td class="s" style="color:%s">%s</td><td class="r">%s</td></tr>'
                    % (
                        i,
                        ubreak(u),
                        E(t),
                        col(sc) if sc is not None else "#6E6C64",
                        sc if sc is not None else "\u2013",
                        (
                            ('<span class="rate %s">%s</span>' % rating(sc))
                            if sc is not None
                            else '<span class="pill na">n/a</span>'
                        ),
                    )
                    for i, u, t, sc in chunk
                )
                + "</table>"
            )
            o.append(
                sec(
                    "Scanned pages and scores" if not k else "Scanned pages and scores (continued)",
                    "Every audited URL with its page score, %s." % rng,
                    tb,
                    True,
                )
            )
            o.append(foot() + "</section>")

    if st:
        o.append(
            '<section class="pg">'
            + hdr(nxt(), N, LG)
            + ptitle("Site-wide checks", "Domain-level checks that apply to every page of the site.")
        )
        o.append(
            sec(
                "Check results",
                "Results for crawling, AI access and security.",
                (
                    '<table class="sw"><tr><th>Check</th><th>Result</th><th>Finding</th></tr>'
                    + "".join(
                        '<tr><td>%s%s</td><td>%s</td><td class="e">%s</td></tr>'
                        % (
                            E(C.BYID[k]["name"]),
                            '<span class="crit">critical</span>' if C.BYID[k]["crit"] else "",
                            pill(v["s"]),
                            E(v["e"]),
                        )
                        for k, v in st.items()
                    )
                    + "</table>"
                ),
                True,
            )
        )
        if sm.get("sitemaps"):
            o.append(
                sec(
                    "Sitemaps found",
                    "Sitemaps discovered and URLs listed in each.",
                    "<table><tr><th>Sitemap</th><th>URLs</th></tr>"
                    + "".join(
                        '<tr><td class="e">%s</td><td>%d</td></tr>' % (E(x["url"]), x["count"])
                        for x in sm["sitemaps"][:15]
                    )
                    + "</table>"
                    + (
                        '<p class="note">...and %d more sitemaps</p>' % (len(sm["sitemaps"]) - 15)
                        if len(sm["sitemaps"]) > 15
                        else ""
                    ),
                )
            )
        o.append(foot() + "</section>")
        listpages()
    if not st:
        listpages()
    for n, (p, s) in enumerate(zip(b["pages"], b["ps"]), 1):
        it = [(k, v) for k, v in p["checks"].items() if not k.startswith("_") and k in C.BYID]
        kind = (p.get("meta") or {}).get("kind") or classify(p["url"])
        o.append(
            '<section class="pg">'
            + hdr(nxt(), N, LG)
            + ptitle(p["url"], UDESC.get(kind, UDESC["other"]), True)
        )
        first = True
        m = p["checks"].get("_lh")
        if m and "error" not in m:
            g = lambda v, a, b2, hi=False: (
                2 if (v >= a if hi else v <= a) else 1 if (v >= b2 if hi else v <= b2) else 0
            )
            mt = [
                ("Performance", m["perf"], g(m["perf"], 90, 50, 1), "90 or higher"),
                ("LCP", "%.1f s" % (m["lcp"] / 1000), g(m["lcp"], 2500, 4000), "2.5 s or less"),
                ("CLS", "%.2f" % m["cls"], g(m["cls"], 0.1, 0.25), "0.10 or less"),
                ("TBT", "%d ms" % m["tbt"], g(m["tbt"], 200, 600), "200 ms or less"),
                ("Weight", "%.1f MB" % (m["weight"] / 1e6), g(m["weight"], 3e6, 5e6), "3 MB or less"),
                ("SEO", m["seo"], g(m["seo"], 90, 70, 1), "90 or higher"),
            ]
            lt = (
                '<table class="lht"><tr>'
                + "".join("<th>%s</th>" % l for l, v, ok, th in mt)
                + "</tr><tr>"
                + "".join(
                    '<td class="v" style="color:%s">%s</td>'
                    % (PASS_C if ok == 2 else WARN_C if ok == 1 else FAIL_C, v)
                    for l, v, ok, th in mt
                )
                + '</tr><tr class="th2">'
                + "".join("<td>Good: %s</td>" % th for l, v, ok, th in mt)
                + "</tr></table>"
            )
            o.append(
                sec(
                    "Lighthouse lab results",
                    "Simulated mobile speed and quality scores from Lighthouse.",
                    '<div class="lhrow">'
                    + lt
                    + (
                        '<div class="lhd">%s<span class="lbl">Page score</span></div>' % ring(s)
                        if s is not None
                        else ""
                    )
                    + "</div>",
                    True,
                )
            )
            first = False
        else:
            o.append(
                sec(
                    "Page score",
                    "Overall score for this page across checks.",
                    (
                        '<div class="lhd left">%s<span class="lbl">Page score</span></div>' % ring(s)
                        if s is not None
                        else ""
                    )
                    + (
                        '<p class="note">Lighthouse lab test could not complete for this page: %s</p>'
                        % E(m["error"][:160])
                        if m
                        else ""
                    ),
                    True,
                )
            )
            first = False
        bad = sorted(
            [(k, v) for k, v in it if v["s"] in ("fail", "warn")],
            key=lambda kv: (kv[1]["s"] != "fail", not C.BYID[kv[0]]["crit"]),
        )
        if bad:
            o.append(
                sec(
                    "Issues (%d)" % len(bad),
                    "Failed and warning checks with fixes.",
                    (
                        '<table><tr><th style="width:15mm">Result</th><th style="width:42mm">Check</th><th>Finding</th><th style="width:58mm">How to fix</th></tr>'
                        + "".join(
                            '<tr><td>%s</td><td>%s%s</td><td class="e">%s</td><td class="e">%s</td></tr>'
                            % (
                                pill(v["s"]),
                                E(C.BYID[k]["name"]),
                                '<span class="crit">critical</span>' if C.BYID[k]["crit"] else "",
                                E(v["e"]),
                                E(C.BYID[k]["fix"]),
                            )
                            for k, v in bad
                        )
                        + "</table>"
                    ),
                    first,
                )
            )
        else:
            o.append(sec("No issues found", "Every applicable check passed on this page.", "", first))
        first = False
        ps_ = [C.BYID[k]["name"] for k, v in it if v["s"] == "pass"]
        if ps_:
            o.append(
                sec(
                    "Passed (%d)" % len(ps_),
                    "Checks this page passed in the audit.",
                    (
                        '<div class="chips">%s</div>'
                        % "".join('<span class="chip">%s</span>' % E(x) for x in ps_)
                    ),
                )
            )
        na = [C.BYID[k]["name"] for k, v in it if v["s"] in ("na", "info")]
        if na:
            o.append(
                sec(
                    "Not applicable or info only",
                    "Checks not applicable or informational for this page.",
                    '<p class="note" style="font-size:8.5pt">%s</p>' % E(", ".join(na)),
                )
            )
        o.append(foot() + "</section>")
    o.append(bookend(False))
    o.append(FITJS + "</body></html>")
    return "".join(o)


VERIFY = {
    "robots": "curl -s {o}/robots.txt",
    "sitemap": "curl -s {o}/sitemap.xml | head",
    "sm_robots": "curl -s {o}/robots.txt | grep -i sitemap",
    "soft404": 'curl -s -o /dev/null -w "%{{http_code}}" {o}/this-page-does-not-exist  # expect 404',
    "llms": "curl -s {o}/llms.txt | head -20",
    "ai_bots": "curl -s {o}/robots.txt  # no Disallow: / for the bots above",
    "https_redir": "curl -sI http://{h}/ | grep -i location",
    "hsts": "curl -sI {o}/ | grep -i strict-transport",
    "title": "curl -sL URL | grep -io '<title>.*</title>'",
    "desc": "curl -sL URL | grep -io '<meta name=.description[^>]*>'",
    "canonical": "curl -sL URL | grep -io '<link[^>]*canonical[^>]*>'",
    "indexable": "curl -sIL URL | grep -i x-robots; curl -sL URL | grep -io '<meta name=.robots[^>]*>'",
    "h1": "curl -sL URL | grep -o '<h1' | wc -l  # expect 1",
    "raw_content": 'curl -sL URL | sed "s/<[^>]*>//g" | wc -w',
    "compression": 'curl -sI -H "Accept-Encoding: br,gzip" URL | grep -i content-encoding',
}


def md_report(b):
    R = b["R"]
    o_ = R["origin"]
    h = b["host"]
    L = []
    L += [
        "# AEO & SEO technical fix plan for %s" % h,
        "",
        "> Generated by the GetXEO AEO & SEO Tech Audit on %s. Audited %d page(s) with %d checks (%s). Overall score: %s/100."
        % (b["date"], len(b["pages"]), len(R["want"]), R["spec"], b["overall"]),
        "",
        "## Instructions for the AI coding agent",
        "This file is written for AI coding agents (Claude Code, Codex, Cursor and similar) working in the repository or CMS of "
        + h
        + ".",
        "",
        "1. Work through the tasks in order: P0 (critical failures) first, then P1 (failures), then P2 (warnings).",
        "2. Most issues come from shared templates/layouts. Find the component that renders the affected URLs and fix it once at the source.",
        "3. Do not change page meaning or remove pages. Keep URLs stable; if a URL must change, add a 301 redirect.",
        "4. After each task, run its Verify step against the live or preview site. Speed numbers are Lighthouse lab results (simulated mobile).",
        "5. Finish by summarising what changed per task and anything you could not fix.",
        "",
    ]
    L += ["## Task list", "", "| ID | Priority | Task | Affected |", "|---|---|---|---|"]
    tid = {}
    for n, x in enumerate(b["iss"], 1):
        t = "P%d-%d" % (x["pri"], n)
        tid[x["id"]] = t
        site = x["urls"][0][0] == "(site-wide)"
        L.append(
            "| %s | %s | %s | %s |"
            % (
                t,
                ["P0 critical", "P1 high", "P2 medium"][x["pri"]],
                x["c"]["name"],
                "site-wide" if site else "%d page(s)" % len(x["urls"]),
            )
        )
    if not b["iss"]:
        L.append("| - | - | No issues found | - |")
    L.append("")
    for x in b["iss"]:
        c = x["c"]
        site = x["urls"][0][0] == "(site-wide)"
        L += [
            "### %s · %s %s" % (tid[x["id"]], c["name"], BT + c["id"] + BT),
            "",
            "- **Area:** " + C.SECTIONS[c["sec"]] + (" · critical check" if c["crit"] else ""),
            "- **Pass when:** " + c["rule"],
            "- **Fix:** " + c["fix"],
        ]
        L.append("- **Affected and evidence:**")
        for u, e, s in x["urls"][:25]:
            L.append(
                "  - %s%s - %s: %s" % ("" if site else BT + u + BT, "site-wide" if site else "", s.upper(), e)
            )
        if len(x["urls"]) > 25:
            L.append("  - ...and %d more pages with the same issue" % (len(x["urls"]) - 25))
        v = VERIFY.get(c["id"]) or (
            "npx lighthouse URL --only-categories=performance,seo --form-factor=mobile"
            if c["id"] in C.PERF
            else None
        )
        v = (
            v.replace("{o}", o_)
            .replace("{h}", h)
            .replace("{{", "{")
            .replace("}}", "}")
            .replace("URL", x["urls"][0][0] if not site else o_ + "/")
            if v
            else None
        )
        L += [
            "- **Verify:** "
            + (
                BT + v + BT
                if v
                else "Re-check the affected URLs, or run the GetXEO AEO & SEO Tech Audit again."
            ),
            "",
        ]
    L += ["## Pages audited", "", "| # | URL | Score | Fails | Warnings |", "|---|---|---|---|---|"]
    for i, (p, s) in enumerate(zip(b["pages"], b["ps"]), 1):
        it = [v["s"] for k, v in p["checks"].items() if not k.startswith("_")]
        L.append("| %d | %s | %s | %d | %d |" % (i, p["url"], s, it.count("fail"), it.count("warn")))
    return "\n".join(L) + "\n"


def main(wd):
    b = build(wd)
    slug = re.sub(r"[^a-z0-9]+", "-", b["host"]).strip("-")
    d = datetime.date.today().isoformat()
    base = "%s/GetXEO-Tech-Audit-%s-%s" % (wd, slug, d)
    open(base + ".html", "w").write(html_report(b))
    open(base + ".md", "w").write(md_report(b))
    if os.path.exists(base + ".pdf"):
        os.remove(base + ".pdf")
    for _ in range(2):
        subprocess.run(
            ["node", ENGINE + "/pdf.mjs", os.path.abspath(base + ".html"), base + ".pdf"],
            env=dict(os.environ, CHROME_PATH=chrome() or "", GX_CHROME_FLAGS=json.dumps(CFLAGS)),
            capture_output=True,
            timeout=200,
        )
        if os.path.exists(base + ".pdf"):
            break
    c = b["cnt"]
    top = "; ".join(
        "%s (%s)"
        % (x["c"]["name"], "site-wide" if x["urls"][0][0] == "(site-wide)" else "%d pages" % len(x["urls"]))
        for x in b["iss"][:3]
    )
    summ = "Overall score %s/100 across %d page(s). %d passed, %d warnings, %d failed. Top issues: %s." % (
        b["overall"],
        len(b["pages"]),
        c["pass"],
        c["warn"],
        c["fail"],
        top or "none",
    )
    jsave(
        wd + "/report.json",
        {"pdf": base + ".pdf", "md": base + ".md", "summary": summ, "pdf_ok": os.path.exists(base + ".pdf")},
    )
    print("PDF=" + base + ".pdf\nMD=" + base + ".md\nSUMMARY=" + summ)


if __name__ == "__main__":
    main(sys.argv[1])

#!/usr/bin/env python3
"""Leonida Daily — static site generator (Python stdlib only).

Reads ../artigos/*.md and generates the site into ./dist/,
ready for Cloudflare Pages (output directory: dist).

Usage: python3 build.py
"""
import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTIGOS = ROOT.parent / "artigos"
DIST = ROOT / "dist"
ASSETS = ROOT / "assets"

SITE_NAME = "Leonida Daily"
SITE_TAGLINE = "GTA 6 news, guides, money and cheats — every claim labeled."
# Troque pelo subdomínio real do Cloudflare Pages (ou domínio próprio) após o 1º deploy.
SITE_URL = "https://leonidadaily.online"
DISCLAIMER = ("Leonida Daily is an unofficial fan site, not affiliated with "
              "Rockstar Games or Take-Two Interactive. GTA and Grand Theft Auto "
              "are trademarks of Take-Two Interactive.")

SEAL_CLASS = {"OFFICIAL": "seal-official", "CONFIRMED": "seal-confirmed",
              "RUMOR": "seal-rumor"}
CAT_HUE = {"GTA 6 News": 187, "News": 187, "Guides": 320, "Money & Cheats": 42}

CSS = """
:root{
  --bg:#0a0e17;--bg2:#0f1524;--card:#131b2e;--card2:#182238;
  --ink:#eef2f8;--muted:#9fb0c7;--faint:#6b7d99;--line:#233152;
  --cyan:#22d3ee;--pink:#f472b6;--amber:#fbbf24;--green:#34d399;--red:#fb7185;
  --serif:Georgia,'Times New Roman',serif;
  --sans:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--ink);font-family:var(--sans);line-height:1.6;
  -webkit-font-smoothing:antialiased}
a{color:var(--cyan);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1140px;margin:0 auto;padding:0 20px}
/* ---------- topbar / masthead ---------- */
.topbar{background:#060a13;border-bottom:1px solid var(--line);font-size:.78rem;color:var(--muted)}
.topbar .wrap{display:flex;justify-content:space-between;gap:16px;padding-top:7px;padding-bottom:7px}
.topbar .live{color:var(--pink);font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.masthead{background:linear-gradient(120deg,#0b1226 0%,#101a3a 45%,#2a1140 100%);
  border-bottom:3px solid transparent;
  border-image:linear-gradient(90deg,var(--cyan),var(--pink),var(--amber)) 1;
  padding:34px 0 26px;text-align:center}
.masthead .kicker{font-size:.72rem;letter-spacing:.42em;text-transform:uppercase;color:var(--cyan);font-weight:700}
.masthead h1,.masthead .brand{font-family:var(--serif);font-size:clamp(2.4rem,7vw,4.2rem);
  line-height:1.05;font-weight:900;letter-spacing:.01em;color:#fff;margin:6px 0 8px}
.masthead .brand a{color:#fff}
.masthead .brand a:hover{text-decoration:none}
.masthead .brand .daily{background:linear-gradient(90deg,var(--cyan),var(--pink));
  -webkit-background-clip:text;background-clip:text;color:transparent}
.masthead p{color:var(--muted);font-size:.98rem;max-width:640px;margin:0 auto}
nav.mainnav{background:var(--bg2);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
nav.mainnav .wrap{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none}
nav.mainnav a{color:var(--ink);font-size:.86rem;font-weight:600;letter-spacing:.04em;
  text-transform:uppercase;padding:12px 14px;white-space:nowrap}
nav.mainnav a:hover{color:var(--cyan);text-decoration:none}
/* ---------- seals ---------- */
.seal{display:inline-block;font-size:.68rem;font-weight:800;letter-spacing:.12em;
  padding:3px 9px;border-radius:999px;text-transform:uppercase;vertical-align:middle}
.seal-official{background:rgba(52,211,153,.16);color:var(--green);border:1px solid var(--green)}
.seal-confirmed{background:rgba(251,191,36,.14);color:var(--amber);border:1px solid var(--amber)}
.seal-rumor{background:rgba(251,113,133,.14);color:var(--red);border:1px solid var(--red)}
.cat{font-size:.72rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--cyan)}
.meta{font-size:.82rem;color:var(--faint)}
/* ---------- home ---------- */
.lead{display:grid;grid-template-columns:1fr;gap:26px;padding:34px 0 8px}
@media(min-width:860px){.lead{grid-template-columns:1.9fr 1fr}}
.lead-card{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}
.hero-art{min-height:230px;display:flex;align-items:flex-end;padding:22px;position:relative;
  background:
   radial-gradient(600px 240px at 85% -10%,hsla(var(--h,187),95%,65%,.55),transparent 60%),
   radial-gradient(500px 260px at 0% 110%,hsla(calc(var(--h,187) + 130),90%,60%,.45),transparent 60%),
   linear-gradient(135deg,#0d1730,#1a0f33)}
.hero-art .sun{position:absolute;right:34px;top:26px;width:74px;height:74px;border-radius:50%;
  background:linear-gradient(180deg,#fde68a,#f472b6);opacity:.9;
  box-shadow:0 0 44px rgba(244,114,182,.65)}
.hero-art .skyline{position:absolute;left:0;right:0;bottom:0;height:64px;opacity:.55;
  background:repeating-linear-gradient(90deg,#05080f 0 26px,transparent 26px 34px),
             repeating-linear-gradient(90deg,transparent 0 12px,#05080f 12px 44px,transparent 44px 58px);
  -webkit-mask-image:linear-gradient(180deg,transparent,#000 55%);mask-image:linear-gradient(180deg,transparent,#000 55%)}
.hero-art figcaption,.hero-art .cap{position:relative;color:#dbe7f5;font-size:.85rem;max-width:85%}
.lead-body{padding:24px 26px 28px}
.lead-body h2{font-family:var(--serif);font-size:clamp(1.55rem,3.4vw,2.3rem);line-height:1.18;margin:10px 0}
.lead-body h2 a{color:#fff}
.lead-body p{color:var(--muted)}
.latest{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 22px}
.latest h3{font-size:.8rem;letter-spacing:.22em;text-transform:uppercase;color:var(--pink);
  border-bottom:1px solid var(--line);padding-bottom:10px;margin-bottom:6px}
.latest ol{list-style:none;counter-reset:lat}
.latest li{counter-increment:lat;padding:11px 0;border-bottom:1px solid rgba(35,49,82,.55)}
.latest li:last-child{border-bottom:none}
.latest li::before{content:counter(lat);font-family:var(--serif);font-weight:900;
  color:var(--cyan);margin-right:10px}
.latest a{color:var(--ink);font-weight:600;font-size:.95rem}
.section-head{display:flex;align-items:baseline;gap:14px;margin:38px 0 18px}
.section-head h2{font-family:var(--serif);font-size:1.6rem;color:#fff}
.section-head::after{content:"";flex:1;height:1px;background:var(--line)}
.grid{display:grid;grid-template-columns:1fr;gap:20px;padding-bottom:8px}
@media(min-width:640px){.grid{grid-template-columns:1fr 1fr}}
@media(min-width:980px){.grid{grid-template-columns:1fr 1fr 1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;
  display:flex;flex-direction:column;transition:transform .15s,border-color .15s}
.card:hover{transform:translateY(-3px);border-color:var(--cyan)}
.card .thumb{height:118px;position:relative;
  background:
   radial-gradient(340px 150px at 88% -20%,hsla(var(--h,187),95%,65%,.6),transparent 60%),
   radial-gradient(300px 160px at 0% 120%,hsla(calc(var(--h,187) + 130),90%,60%,.5),transparent 60%),
   linear-gradient(135deg,#0d1730,#1a0f33)}
.card .thumb .seal{position:absolute;left:14px;bottom:12px;background:rgba(6,10,19,.82)}
.card .thumb img{width:100%;height:100%;object-fit:cover;display:block}
.hero-img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;border-radius:14px}
.lead-card .hero-img{border-radius:0}
.lead-hero{position:relative}
.lead-hero .seal{position:absolute;left:18px;bottom:16px;background:rgba(6,10,19,.82)}
.card .body{padding:18px 20px 20px;display:flex;flex-direction:column;gap:8px;flex:1}
.card h3{font-family:var(--serif);font-size:1.18rem;line-height:1.3}
.card h3 a{color:#fff}
.card p{color:var(--muted);font-size:.92rem;flex:1}
.legend{background:var(--bg2);border:1px solid var(--line);border-radius:14px;
  padding:24px 26px;margin:36px 0 46px}
.legend h2{font-family:var(--serif);color:#fff;margin-bottom:12px}
.legend ul{list-style:none;display:grid;gap:10px;color:var(--muted);font-size:.94rem}
@media(min-width:760px){.legend ul{grid-template-columns:1fr 1fr 1fr}}
/* ---------- article ---------- */
article.post{max-width:760px;margin:0 auto;padding:34px 20px 10px}
.crumbs{font-size:.82rem;color:var(--faint);margin-bottom:16px}
.crumbs a{color:var(--muted)}
.post h1{font-family:var(--serif);font-size:clamp(1.9rem,5vw,2.9rem);line-height:1.15;color:#fff;margin:12px 0 14px}
.byline{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;color:var(--muted);
  font-size:.88rem;border-top:1px solid var(--line);border-bottom:1px solid var(--line);
  padding:12px 0;margin-bottom:24px}
.post .hero-art{border-radius:14px;margin-bottom:8px;min-height:260px}
.post figure{margin-bottom:26px}
.post figcaption{font-size:.82rem;color:var(--faint);padding:9px 2px 0}
.post .lede{font-size:1.14rem;color:#d7e2f0;line-height:1.65}
.post p{margin:0 0 17px;color:#c9d6e8;font-size:1.03rem}
.post h2{font-family:var(--serif);color:#fff;font-size:1.55rem;line-height:1.25;margin:34px 0 13px}
.post h3{color:#fff;font-size:1.15rem;margin:26px 0 10px}
.post ul,.post ol{margin:0 0 18px 22px;color:#c9d6e8}
.post li{margin-bottom:8px}
.post hr{border:none;border-top:1px solid var(--line);margin:30px 0}
.post table{width:100%;border-collapse:collapse;margin:0 0 22px;font-size:.93rem;display:block;overflow-x:auto}
.post th,.post td{border:1px solid var(--line);padding:9px 12px;text-align:left;vertical-align:top}
.post th{background:var(--card2);color:#fff}
.post tr:nth-child(even) td{background:rgba(19,27,46,.6)}
.post code{background:var(--card2);padding:1px 6px;border-radius:5px;font-size:.92em}
.tags{display:flex;flex-wrap:wrap;gap:8px;margin:30px 0 6px}
.tags span{font-size:.78rem;color:var(--muted);border:1px solid var(--line);
  border-radius:999px;padding:4px 11px}
.related{max-width:1140px;margin:10px auto 0;padding:0 20px 44px}
/* ---------- footer ---------- */
footer{background:#060a13;border-top:1px solid var(--line);margin-top:20px;padding:34px 0 40px}
footer .brand{font-family:var(--serif);font-size:1.5rem;color:#fff;font-weight:900}
footer p{color:var(--faint);font-size:.86rem;max-width:760px;margin-top:10px}
footer nav{margin-top:14px;display:flex;gap:18px;flex-wrap:wrap}
footer nav a{color:var(--muted);font-size:.88rem}
"""


def parse_article(path):
    text = path.read_text(encoding="utf-8")
    meta = {}
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = text[end + 4:].lstrip("\n")
    return meta, body


def plain(md):
    md = re.sub(r"\[LINK INTERNO:\s*([^\]]+)\]", r"\1", md)
    md = re.sub(r"\*\*([^*]+)\*\*", r"\1", md)
    md = re.sub(r"\*([^*]+)\*", r"\1", md)
    return md.strip()


def inline(md, title_to_slug):
    """Inline markdown -> HTML. Internal links resolved by article title."""
    out = html.escape(md)

    def internal(m):
        title = html.unescape(m.group(1)).strip()
        slug = title_to_slug.get(title)
        if slug:
            return f'<a href="/{slug}/">{html.escape(title)}</a>'
        print(f"  ! LINK INTERNO sem destino: {title}")
        return html.escape(title)

    out = re.sub(r"\[LINK INTERNO:\s*([^\]]+)\]", internal, out)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
                 r'<a href="\2" rel="noopener" target="_blank">\1</a>', out)
    out = re.sub(r"(?<!href=\")(?<!>)(https?://[^\s<)]+)",
                 r'<a href="\1" rel="noopener" target="_blank">\1</a>', out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", out)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return out


IMG_RE = re.compile(r'\[IMAGEM:[^\]]*?alt="([^"]*)"[^\]]*?legenda="([^"]*)"[^\]]*\]')


def asset_rel(slug):
    """Caminho público da imagem do artigo, ou None se ainda não gerada."""
    return f"/assets/{slug}.jpg" if (ASSETS / f"{slug}.jpg").exists() else None


def hero_html(alt, legenda, hue, slug=None):
    src = asset_rel(slug) if slug else None
    if src:
        return (f'<figure><img class="hero-img" src="{src}" '
                f'alt="{html.escape(alt)}" loading="lazy" width="1200" height="675">'
                f'<figcaption>{html.escape(legenda)}</figcaption></figure>')
    return (f'<figure><div class="hero-art" style="--h:{hue}" role="img" '
            f'aria-label="{html.escape(alt)}"><span class="sun"></span>'
            f'<span class="skyline"></span></div>'
            f'<figcaption>{html.escape(legenda)}</figcaption></figure>')


def md_to_html(body, title_to_slug, hue, slug=None):
    lines = body.splitlines()
    out, i, first_para = [], 0, True
    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            i += 1
            continue
        m = IMG_RE.search(s)
        if m:
            out.append(hero_html(m.group(1), m.group(2), hue, slug))
            i += 1
            continue
        if s.startswith("# "):            # H1 já vai no template
            i += 1
            continue
        if s.startswith("## "):
            out.append(f"<h2>{inline(s[3:], title_to_slug)}</h2>")
            i += 1
            continue
        if s.startswith("### "):
            out.append(f"<h3>{inline(s[4:], title_to_slug)}</h3>")
            i += 1
            continue
        if s == "---":
            out.append("<hr>")
            i += 1
            continue
        if s.startswith("|"):             # tabela
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, rest = rows[0], [r for r in rows[1:]
                                   if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
            th = "".join(f"<th>{inline(c, title_to_slug)}</th>" for c in head)
            trs = "".join("<tr>" + "".join(
                f"<td>{inline(c, title_to_slug)}</td>" for c in r) + "</tr>" for r in rest)
            out.append(f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>")
            continue
        if re.match(r"^[-*] ", s):        # lista não ordenada
            items = []
            while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
                items.append(re.sub(r"^\s*[-*] ", "", lines[i]).strip())
                i += 1
            out.append("<ul>" + "".join(
                f"<li>{inline(x, title_to_slug)}</li>" for x in items) + "</ul>")
            continue
        if re.match(r"^\d+\. ", s):       # lista ordenada
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\. ", lines[i]):
                items.append(re.sub(r"^\s*\d+\. ", "", lines[i]).strip())
                i += 1
            out.append("<ol>" + "".join(
                f"<li>{inline(x, title_to_slug)}</li>" for x in items) + "</ol>")
            continue
        # parágrafo (junta linhas seguintes até linha em branco/estrutura)
        para = [s]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("#", "|", "---")) or IMG_RE.search(nxt)
                    or re.match(r"^([-*] |\d+\. )", nxt)):
                break
            para.append(nxt)
            i += 1
        cls = ' class="lede"' if first_para else ""
        first_para = False
        out.append(f"<p{cls}>{inline(' '.join(para), title_to_slug)}</p>")
    return "\n".join(out)


def excerpt(body, limit=155):
    for block in body.split("\n\n"):
        b = block.strip()
        if b and not b.startswith(("#", "[", "|", "-", "---")):
            text = plain(" ".join(b.splitlines()))
            if len(text) > limit:
                text = text[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
            return text
    return SITE_TAGLINE


def fmt_date(iso):
    try:
        return date.fromisoformat(iso).strftime("%B %-d, %Y")
    except ValueError:
        return iso


def seal_badge(selo):
    return f'<span class="seal {SEAL_CLASS.get(selo, "seal-confirmed")}">{html.escape(selo)}</span>'


def page(title, description, canonical, body_html, og_type="website", jsonld=None,
         og_image=None):
    ld = f'<script type="application/ld+json">{json.dumps(jsonld)}</script>' if jsonld else ""
    og_img = (f'<meta property="og:image" content="{SITE_URL}{og_image}">\n'
              f'<meta name="twitter:image" content="{SITE_URL}{og_image}">'
              if og_image else "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{SITE_URL}{canonical}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{SITE_URL}{canonical}">
{og_img}
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%230b1226'/%3E%3Ctext x='32' y='44' font-family='Georgia' font-size='36' font-weight='900' fill='%2322d3ee' text-anchor='middle'%3EL%3C/text%3E%3C/svg%3E">
<style>{CSS}</style>
{ld}
</head>
<body>
{body_html}
<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{&quot;token&quot;: &quot;a956217fec9340b09d5e6ca89927b962&quot;}}'></script>
</body>
</html>
"""


def chrome(main_html, brand_as_h1=False):
    brand = (f'<h1>Leonida <span class="daily">Daily</span></h1>' if brand_as_h1
             else '<div class="brand"><a href="/">Leonida <span class="daily">Daily</span></a></div>')
    today = date.today().strftime("%A, %B %-d, %Y")
    return f"""
<div class="topbar"><div class="wrap"><span>{today}</span>
<span><span class="live">● Leonida</span> &nbsp;Unofficial GTA 6 coverage</span></div></div>
<header class="masthead"><div class="wrap">
<div class="kicker">Vice City · Leonida Keys · Grassrivers</div>
{brand}
<p>{SITE_TAGLINE}</p>
</div></header>
<nav class="mainnav"><div class="wrap">
<a href="/">Home</a><a href="/#news">News</a><a href="/#guides">Guides</a>
<a href="/#money">Money &amp; Cheats</a><a href="/about/">About</a>
</div></nav>
<main>{main_html}</main>
<footer><div class="wrap">
<div class="brand">Leonida Daily</div>
<p>{DISCLAIMER}</p>
<p>Every story is labeled OFFICIAL, CONFIRMED or RUMOR, with sources linked in the article.</p>
<nav><a href="/">Home</a><a href="/about/">About</a><a href="/sitemap.xml">Sitemap</a></nav>
</div></footer>
"""


def card(a):
    hue = CAT_HUE.get(a["categoria"], 187)
    src = asset_rel(a["slug"])
    thumb = (f'<img src="{src}" alt="{html.escape(a["titulo_seo"])}" loading="lazy">'
             if src else "")
    return f"""<article class="card">
<div class="thumb" style="--h:{hue}">{thumb}{seal_badge(a['selo'])}</div>
<div class="body">
<div><span class="cat">{html.escape(a['categoria'])}</span>
<span class="meta"> · {fmt_date(a['atualizado'])}</span></div>
<h3><a href="/{a['slug']}/">{html.escape(a['titulo_seo'])}</a></h3>
<p>{html.escape(a['excerpt'])}</p>
</div></article>"""


def build():
    files = sorted(ARTIGOS.glob("*.md"))
    if not files:
        raise SystemExit(f"Nenhum artigo em {ARTIGOS}")
    articles = []
    for f in files:
        meta, body = parse_article(f)
        meta["body"] = body
        meta["excerpt"] = excerpt(body)
        meta.setdefault("selo", "CONFIRMED")
        meta.setdefault("categoria", "News")
        meta.setdefault("atualizado", date.today().isoformat())
        meta["_file"] = f.name
        articles.append(meta)
    articles.sort(key=lambda a: (a["atualizado"], a["_file"]), reverse=True)
    title_to_slug = {a["titulo_seo"]: a["slug"] for a in articles}

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    if ASSETS.exists():
        shutil.copytree(ASSETS, DIST / "assets",
                        ignore=shutil.ignore_patterns("*.png", "*.webp", ".*"))
        print(f"  assets: {len(list((DIST / 'assets').glob('*.jpg')))} imagens")

    # ---- páginas de artigo ----
    for a in articles:
        hue = CAT_HUE.get(a["categoria"], 187)
        body_html = md_to_html(a["body"], title_to_slug, hue, a["slug"])
        tags = [t.strip() for t in a.get("etiquetas", "").split(",") if t.strip()]
        tags_html = ('<div class="tags">' + "".join(
            f"<span>{html.escape(t)}</span>" for t in tags) + "</div>") if tags else ""
        related = [x for x in articles if x["slug"] != a["slug"]
                   and x["categoria"] == a["categoria"]][:3]
        if len(related) < 3:
            related += [x for x in articles if x["slug"] != a["slug"]
                        and x not in related][:3 - len(related)]
        related_html = ('<section class="related"><div class="section-head">'
                        '<h2>More from Leonida Daily</h2></div><div class="grid">'
                        + "".join(card(x) for x in related) + "</div></section>")
        main = f"""
<article class="post">
<div class="crumbs"><a href="/">Home</a> / {html.escape(a['categoria'])}</div>
<div>{seal_badge(a['selo'])} <span class="cat">{html.escape(a['categoria'])}</span></div>
<h1>{html.escape(a['titulo_seo'])}</h1>
<div class="byline"><span>By <strong>Leonida Daily Staff</strong></span>
<span>Updated {fmt_date(a['atualizado'])}</span></div>
{body_html}
{tags_html}
</article>
{related_html}"""
        jsonld = {
            "@context": "https://schema.org", "@type": "NewsArticle",
            "headline": a["titulo_seo"], "description": a["excerpt"],
            "datePublished": a["atualizado"], "dateModified": a["atualizado"],
            "author": {"@type": "Organization", "name": "Leonida Daily Staff"},
            "publisher": {"@type": "Organization", "name": SITE_NAME},
            "mainEntityOfPage": f"{SITE_URL}/{a['slug']}/",
            "articleSection": a["categoria"],
            "keywords": a.get("etiquetas", ""),
        }
        if asset_rel(a["slug"]):
            jsonld["image"] = f"{SITE_URL}{asset_rel(a['slug'])}"
        out = DIST / a["slug"]
        out.mkdir()
        (out / "index.html").write_text(page(
            f"{a['titulo_seo']} | {SITE_NAME}", a["excerpt"],
            f"/{a['slug']}/", chrome(main), og_type="article", jsonld=jsonld,
            og_image=asset_rel(a["slug"])),
            encoding="utf-8")
        print(f"  /{a['slug']}/")

    # ---- home ----
    lead, rest = articles[0], articles[1:]
    lead_hue = CAT_HUE.get(lead["categoria"], 187)
    latest = "".join(
        f'<li><a href="/{a["slug"]}/">{html.escape(a["titulo_seo"])}</a><br>'
        f'{seal_badge(a["selo"])} <span class="meta">{fmt_date(a["atualizado"])}</span></li>'
        for a in articles[:5])
    sections = ""
    for anchor, label, cats in [("news", "Latest News", {"GTA 6 News", "News"}),
                                ("guides", "Guides", {"Guides"}),
                                ("money", "Money & Cheats", {"Money & Cheats"})]:
        items = [a for a in articles if a["categoria"] in cats]
        if items:
            sections += (f'<section id="{anchor}"><div class="section-head">'
                         f"<h2>{label}</h2></div><div class=\"grid\">"
                         + "".join(card(a) for a in items) + "</div></section>")
    lead_src = asset_rel(lead["slug"])
    lead_hero = (
        f'<div class="lead-hero"><img class="hero-img" src="{lead_src}" '
        f'alt="{html.escape(lead["titulo_seo"])}" width="1200" height="675">'
        f'{seal_badge(lead["selo"])}</div>' if lead_src else
        f'<div class="hero-art" style="--h:{lead_hue}" role="img" '
        f'aria-label="Leonida skyline at dusk, neon Vice City style illustration">'
        f'<span class="sun"></span><span class="skyline"></span>'
        f'<span class="cap">{seal_badge(lead["selo"])}</span></div>')
    home_main = f"""
<div class="wrap">
<section class="lead">
<article class="lead-card">
{lead_hero}
<div class="lead-body">
<span class="cat">{html.escape(lead['categoria'])}</span>
<span class="meta"> · Updated {fmt_date(lead['atualizado'])}</span>
<h2><a href="/{lead['slug']}/">{html.escape(lead['titulo_seo'])}</a></h2>
<p>{html.escape(lead['excerpt'])}</p>
</div></article>
<aside class="latest"><h3>The Latest</h3><ol>{latest}</ol></aside>
</section>
{sections}
<section class="legend"><h2>How we label the news</h2><ul>
<li>{seal_badge('OFFICIAL')} Published by Rockstar Games or Take-Two. We link the source.</li>
<li>{seal_badge('CONFIRMED')} Verified by independent testing or two agreeing sources.</li>
<li>{seal_badge('RUMOR')} Reported, leaked or estimated — not confirmed. Treat it that way.</li>
</ul></section>
</div>"""
    (DIST / "index.html").write_text(page(
        f"{SITE_NAME} — GTA 6 News, Guides, Money & Cheats",
        "GTA 6 news, guides, money methods and cheats from Leonida. "
        "Every claim labeled OFFICIAL, CONFIRMED or RUMOR, with sources.",
        "/", chrome(home_main, brand_as_h1=True),
        og_image=asset_rel(lead["slug"])), encoding="utf-8")
    print("  / (home)")

    # ---- about ----
    about_main = f"""
<article class="post">
<div class="crumbs"><a href="/">Home</a> / About</div>
<h1>About Leonida Daily</h1>
<div class="byline"><span>By <strong>Leonida Daily Staff</strong></span></div>
<p class="lede">Leonida Daily is an English-language news site covering one game:
Grand Theft Auto VI — its updates, map, missions, money methods and cheats.</p>
<h2>How we work</h2>
<p>Every article carries a label. <strong>OFFICIAL</strong> means Rockstar Games or
Take-Two published it. <strong>CONFIRMED</strong> means independent testing or two
agreeing sources verified it. <strong>RUMOR</strong> means it is reported, leaked or
estimated, and we say so in the headline's label, not buried at the bottom.</p>
<p>Sources are linked in every article, and pages are updated when a patch changes
the facts — glitches that get patched are marked patched, with the date.</p>
<h2>Disclaimer</h2>
<p>{DISCLAIMER}</p>
<p>All game names, places and characters belong to their respective owners.
Article header images are official Grand Theft Auto VI screenshots and artwork
published by Rockstar Games, credited in each caption and used for editorial
news coverage.</p>
</article>"""
    about_dir = DIST / "about"
    about_dir.mkdir()
    (about_dir / "index.html").write_text(page(
        f"About | {SITE_NAME}",
        "About Leonida Daily: unofficial GTA 6 news with every claim labeled "
        "OFFICIAL, CONFIRMED or RUMOR.",
        "/about/", chrome(about_main)), encoding="utf-8")
    print("  /about/")

    # ---- sitemap + robots ----
    urls = [("/", articles[0]["atualizado"]), ("/about/", articles[0]["atualizado"])]
    urls += [(f"/{a['slug']}/", a["atualizado"]) for a in articles]
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "".join(f"<url><loc>{SITE_URL}{u}</loc><lastmod>{d}</lastmod></url>\n"
                         for u, d in urls) + "</urlset>\n")
    (DIST / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    print(f"OK: {len(articles)} artigos + home + about -> {DIST}")


if __name__ == "__main__":
    build()

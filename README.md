# Leonida Daily

English-language GTA 6 news site: updates, guides, money methods and cheats.
Every claim is labeled **OFFICIAL**, **CONFIRMED** or **RUMOR**, with sources
linked in each article.

> **Disclaimer:** Leonida Daily is an unofficial fan site, not affiliated with
> Rockstar Games or Take-Two Interactive. GTA and Grand Theft Auto are
> trademarks of Take-Two Interactive.

## Stack

- Articles in Markdown (`../artigos/*.md`, frontmatter + body)
- Static generator in pure Python stdlib (`build.py`) — no Node, no frameworks
- Hosting: Cloudflare Pages (free tier, `*.pages.dev` subdomain for now)

## Build

```bash
python3 build.py
```

Reads `../artigos/*.md` and generates the full site into `dist/`:
home, one page per article at `/<slug>/`, `/about/`, `sitemap.xml`, `robots.txt`.

`dist/` is committed on purpose so the first Cloudflare Pages deploy works
even without a build step. Regenerate and commit it after editing articles —
or let Pages build it (below) and stop committing `dist/`.

## Deploy — Cloudflare Pages (free)

1. Push to GitHub with the repo root containing both `artigos/` (the Markdown
   source) and `site/` (this folder) — `build.py` reads `../artigos/*.md`.
2. Cloudflare dashboard → **Workers & Pages → Create → Pages →
   Connect to Git** → pick this repository.
3. Build settings:
   - **Build command:** `python3 build.py`
   - **Build output directory:** `dist`
   - **Root directory:** `site`
4. Deploy. You get a free `https://<project>.pages.dev` URL.
   Every push to the production branch redeploys automatically.

No-build alternative: build command empty, output directory `dist`
(uses the committed `dist/`).

After the first deploy, set `SITE_URL` at the top of `build.py` to the real
`pages.dev` URL (or custom domain) and rebuild, so the sitemap and Open Graph
URLs are correct. Canonical tags are relative and work either way.

## Adding an article

Drop a new `.md` file in `../artigos/` with the same frontmatter
(`titulo_seo`, `slug`, `categoria`, `etiquetas`, `tipo`, `selo`, `atualizado`),
run `python3 build.py`, commit, push. Internal links use
`[LINK INTERNO: Exact Article Title]` and are resolved to slugs at build time.

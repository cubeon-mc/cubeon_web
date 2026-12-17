# Cubeon Web

The official Cubeon website, backend endpoints and Cubeon Bench in one
repository. Deployed at [www.ylet.online](https://www.ylet.online/) with
Vercel from the repository root.

Cubeon Bench is intentionally kept inside this repository so the public website,
landing pages, downloads page, and desktop packaging all use one source tree.
There is no separate `cubeon_bench` organization repository.

## Contents

| Path | Purpose |
| --- | --- |
| `index.html`, `404.html` | Home page and not-found fallback |
| `pages/` | Content and error pages, served at clean root URLs (`/docs`, `/store`, `/about`, ...) |
| `assets/` | Website CSS, JS, screenshots, fonts and cosmetics catalog |
| `api/` | Vercel Node functions: `doctor.js`, `cosmetics.js`, `status.js` |
| `server/` | Shared server helpers (`neon.js`) |
| `worker/` | Cloudflare Workers for skins, invites, friends, downloads, waitlist and client/rust delivery |
| `cubeon-bench/` | Cubeon Bench: browser texture, skin and resource-pack editor (`/cubeon-bench`) and desktop app downloads (`/cubeon-bench/downloads`) |
| `docs/` | Backend, SEO, Doctor, delivery and architecture documentation |
| `tools/` | Offline tests, content maintenance and social-card/preview generators |

Related repositories:

- [cubeon_launcher](https://github.com/cubeon-mc/cubeon_launcher) — desktop launcher
- [cubeon_client](https://github.com/cubeon-mc/cubeon_client) — in-game client mods

## Deploying on Vercel

1. Import `cubeon-mc/cubeon_web` in Vercel.
2. Leave **Root Directory** at the repository root.
3. Framework preset: **Other** (no build command; `vercel.json` enables
   `cleanUrls`, `trailingSlash: false`, redirects, rewrites and function config).
4. Set server-side environment variables as needed: `GROQ_API_KEY`,
   `KILO_API_KEY`, `NEON_DATABASE_URL` (see `.env.example`). Never expose
   them as public browser variables.

How routing works:

- Content pages live in `pages/*.html` and are rewritten from clean URLs
  (`/docs` → `/pages/docs.html`). Old `/pages/...` paths redirect to the
  clean root URLs.
- Error responses (`403`, `404`, `429`, `500`, `502`, `503`) are served by
  `api/status.js`, which bundles the HTML pages via `includeFiles`.
- Cubeon Bench is static under `cubeon-bench/`; `/cubeon-bench` serves its
  landing page, `/cubeon-bench/workspace` serves the editor and
  `/cubeon-bench/downloads` serves the Linux and Windows desktop downloads. Its
  service worker stays scoped to `/cubeon-bench/`.

The Bench desktop app is built by `.github/workflows/bench-desktop.yml` from
`cubeon-bench/desktop`. Pushing a `bench-v*` tag publishes the Linux `.deb`,
Linux `.AppImage`, Windows NSIS installer and SHA-256 checksums to GitHub
Releases; see `cubeon-bench/desktop/README.md`.

## Local development and tests

```bash
# Static preview with clean routing can be tested with Vercel CLI:
npx vercel dev

# Offline checks
python3 tools/test_website_seo.py
python3 tools/test_website_indexnow.py
python3 tools/test_web_download_count.py
node tools/test_website_store.cjs
node tools/test_webdoctor_core.cjs
node tools/test_webdoctor_endpoint.cjs
node worker/test-worker.mjs
```

Cubeon Bench also has its own tools under `cubeon-bench/tools/`:

```bash
cd cubeon-bench
python3 tools/serve.py --port 8000   # http://127.0.0.1:8000/cubeon-bench/
node tools/test_entry.mjs
node tools/test_preview.mjs
python3 tools/test_landing.py        # optional Playwright review
```

Optional browser checks need Playwright and Chromium (`tools/test_website_browser.py`,
`tools/test_website_store.cjs --browser`).

## License

GNU General Public License v3.0. See `LICENSE` and `Copyright`.

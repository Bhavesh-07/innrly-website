# Innrly Implementation & Verification Status Report

**Date:** 2026-11-30  
**Repository:** `D:\python project\innrly-git`  
**Audit Pack:** `D:\python project\innrly-git\Innrly-Developer-Pack-2026-11-27\01-Developer`  
**Verification Environment:** Local MySQL 8.4.7 (`127.0.0.1:3306`, `innrly_leads`), Python FastAPI (`http://127.0.0.1:8005`), Node SSR Frontend (`http://localhost:3000`)

---

## Executive Summary Table

| Ticket | Priority | Summary | Status | Scope Done / Remaining |
|---|---|---|---|---|
| **N1** | P0 | Remove `x.com/innrly` from Schema & Footer; add LinkedIn + App Store + Google Play to `sameAs` | **Done (Local)** | Fixed in code + local DB. Pending production deploy & Vimal confirming no official X account exists. |
| **D11** | P0 | Deploy final `robots.txt` (AI crawlers allowed) & `llms.txt` | **Done (Local)** | Updated static files, SSR routes/server fallbacks, FastAPI fallback, and local MySQL `site_settings`. Pending live DB migration + deploy. |
| **D1** | P0 | Fix 2 broken blog links (`ota-reconciliation` & `Select-Service%20Hotels`) | **Partially Done** | Fixed `/blog/exception-based-hotel-back-office-automation` in local MySQL & SQL script. `/blog/select-service-revenue-protection` only exists on live DB (`404` in local dump) — SQL fix prepared in migration script for production run. |
| **D10** | P0 | `app.innrly.com/robots.txt` as `text/plain` + `X-Robots-Tag: noindex, nofollow` | **Not Done** | `app.innrly.com` is a separate Angular/IIS deployment outside `D:\python project\innrly-git`. Deployment instructions provided. |
| **D14** | P1 | Remove `/solutions/labor-workforce` related cards on 9 labor posts | **Done (Local)** | Removed from `RELATED_BY_SLUG` and `getRelatedLinks()` fallback in `blog.$slug.tsx`, plus SQL cleanup rule added. Verified `0` occurrences across all 9 posts on `localhost:3000`. |
| **N2** | P2 | Point `/compare/innrly-vs-inn-flow` links to `/blog/innrly-vs-inn-flow` | **Partially Done** | Local codebase/DB shows `0` occurrences on `/blog` and blog posts. Added `REPLACE` rule to production SQL migration script in case a post added on live DB contains it. |
| **D4** | P1 | Confirm/update Aptech `"Budgeting + forecasting"` comparison row | **Not Done (Blocked)** | Waiting on Vimal's decision (`No` vs `"Labor budgets in Innrly Shift"`). Currently renders `Yes` (`true`) on `/compare/innrly-vs-aptech`. |
| **D7** | P1 | Real `BlogPosting` JSON-LD `datePublished`, `dateModified` (ISO-8601 timezone), `author`, and `image` | **Done (Local)** | Fixed missing `updatedAt` mapping, `featuredImage` property bug, and added `formatIsoWithOffset()` (`-05:00`) in `blog.$slug.tsx`. Note: check live production `blogs.created_at` so all 31 posts don't share `2026-08-20`. |
| **D16** | P1 | Real `lastmod` dates in `sitemap.xml` instead of blanket deploy date | **Done (Local)** | Updated `sitemap[.]xml.ts` to use per-section dates and prefer `dbRow.updated_at`. Verified 84 URLs across 6 distinct `lastmod` dates on `localhost:3000/sitemap.xml`. |
| **D17** | P2 | Mobile page speed / LCP optimization & bundle code splitting | **Partially Done** | Split `openTrialModal`, lazy-loaded root overlays (`TrialModal`, `CookieConsent`, `CursorGlow`, `Toaster`) & desktop-only `HeroNightAudit`, added `manualChunks`. Main client entry shrank from `785.77 kB` -> `562.45 kB` (`156.24 kB` gzip). Live Lighthouse LCP `< 4s` must still be verified after production deploy. |
| **D13** | P2 | Remove duplicate GA4 ID (`G-TJZT02L07P` vs `G-670BJCN7K6`) | **Not Done (Blocked)** | Waiting on Vimal's choice between `G-TJZT02L07P` (frontend/DB default) and `G-670BJCN7K6` (inside `GTM-NF2VZN8`). |
| **D19** | P2 | Confirm phone support (`833-311-0777`) stays on `/pricing` Professional only | **Done / Pending Confirm** | Verified `833-311-0777` appears on `/pricing` (`True`) and not on `/` (`False`). Keeping as-is unless Vimal requests tier changes. |
| **Extra** | Bugfix | Local MySQL routing + missing uploaded blog featured images | **Done (Local)** | Updated `backend/.env.local` from stopped MariaDB (`3307`) to MySQL 8.4.7 (`3306`); downloaded missing `blog_1792393412_Exception-BasedHotelAutomation.jpg` and `blog_1790864165_8.jpg` into `backend/uploads/`. |

---

## Detailed Change-by-Change Verification

### 1. Ticket N1 — Remove `x.com/innrly` from Schema & Footer (Done Locally)
* **Files Changed:**
  * `frontend/src/routes/__root.tsx`: Replaced `sameAs` in Organization JSON-LD with LinkedIn, Google Play (`com.mystic.innrly`), Innrly iOS (`id1575666312`), and Innrly Shift iOS (`id6803081220`).
  * `frontend/src/components/site/Footer.tsx`: Removed `"https://x.com/innrly"` default fallback and filtered out `x.com/innrly` if fetched from settings.
  * `scripts/apply_developer_pack_fixes_20261127.sql`: Clears `social_twitter` in `site_settings` if it matches `%x.com/innrly%`.
* **Verification Observed:**
  * `GET http://localhost:3000/` → `200`, `x.com/innrly` count = `0`, all 4 `sameAs` URLs present.
* **Remaining:** Deploy updated frontend + run SQL migration on production; confirm Vimal does not have another official X handle.

---

### 2. Ticket D11 — Deploy Final `robots.txt` and `llms.txt` (Done Locally)
* **Files Changed:**
  * `frontend/public/robots.txt` (overwritten from `robots.txt-innrly.com.txt`)
  * `frontend/public/llms.txt` (overwritten from pack `llms.txt`)
  * `frontend/src/routes/llms[.]txt.ts` (updated hardcoded SSR fallback string to match new `llms.txt`)
  * `frontend/run-server.mjs` (updated `/robots.txt` and `/llms.txt` fallbacks to read `public/robots.txt` & `public/llms.txt` cleanly)
  * `backend/app.py` (updated `get_robots_txt()` default fallback to read `frontend/public/robots.txt`)
  * Local MySQL `innrly_leads.site_settings` updated (`robots_txt`, `llms_txt`).
* **Verification Observed:**
  * `GET http://localhost:3000/robots.txt` → `200`, `Content-Type: text/plain; charset=utf-8`, `November 27, 2026` header present, `GPTBot=1`, `ClaudeBot=1`.
  * `GET http://localhost:3000/llms.txt` → `200`, `Content-Type: text/plain; charset=utf-8`, `llmstxtgenerate=0`, `4276 Hwy 51=1`, `labor-workforce=0`.
* **Remaining:** Execute `scripts/apply_developer_pack_fixes_20261127.sql` against production MySQL (`innrly_leads.site_settings`) and deploy backend + frontend.

---

### 3. Ticket D1 — Fix 2 Broken Blog Links (Partially Done)
* **Changes Applied:**
  * Fixed `/blog/exception-based-hotel-back-office-automation` (`ota-reconciliation` → `/blog/ota-reconciliation-guide`) in local MySQL and in `scripts/apply_developer_pack_fixes_20261127.sql`.
  * Added `REPLACE` fixes for `Select-Service%20Hotels` and `Select-Service Hotels` → `/industries/select-service` in `scripts/apply_developer_pack_fixes_20261127.sql`.
* **Verification Observed:**
  * `GET http://localhost:3000/blog/exception-based-hotel-back-office-automation` → `200`, `count('ota-reconciliation"') = 0`, `count('/blog/ota-reconciliation-guide') = 2`.
  * `GET http://localhost:3000/blog/select-service-revenue-protection` → `404` locally (that slug exists in production DB, not in local DB dump).
* **Remaining:** Run `scripts/apply_developer_pack_fixes_20261127.sql` on production MySQL so `/blog/select-service-revenue-protection` and production `/blog/exception-based-hotel-back-office-automation` update cleanly.

---

### 4. Ticket D10 — `app.innrly.com` `robots.txt` + `noindex` Header (Not Done — External Repo)
* **Why Not Done Here:** `app.innrly.com` is an Angular app deployed separately from `D:\python project\innrly-git`.
* **Remaining Exact Steps for `app.innrly.com` Deployment:**
  1. Place `robots.txt-app.innrly.com.txt` as `robots.txt` in `app.innrly.com` root and exclude real files (`IsFile` negate) in IIS URL Rewrite + ensure `.txt` maps to `text/plain`.
  2. Add `<meta name="robots" content="noindex, nofollow" />` in its `index.html`.
  3. Add `<add name="X-Robots-Tag" value="noindex, nofollow" />` under `<httpProtocol><customHeaders>` in its IIS `web.config`.

---

### 5. Ticket D14 — Fix Related Reading Cards on 9 Labor Posts (Done Locally)
* **Files Changed:**
  * `frontend/src/routes/blog.$slug.tsx`: Removed `/solutions/labor-workforce` links from `RELATED_BY_SLUG` (`hotel-labor-cost-percentage`, `mpor-explained`, `labor-cost-blind-spots`) and `getRelatedLinks()` fallback.
  * `scripts/apply_developer_pack_fixes_20261127.sql`: Replaces any inline `/solutions/labor-workforce` in `blogs.content`.
* **Verification Observed:**
  * All 9 labor posts listed in the audit returned `200` with `labor-workforce = 0` on `http://localhost:3000`.
* **Remaining:** Deploy updated frontend build to production + run SQL migration script.

---

### 6. Ticket N2 — Repoint `/compare/innrly-vs-inn-flow` Links (Partially Done)
* **Changes Applied:**
  * Verified `/blog`, `/blog/innrly-vs-inn-flow`, and `/blog/best-hotel-accounting-software` contain `0` links to `/compare/innrly-vs-inn-flow` locally.
  * Added SQL `REPLACE` in `scripts/apply_developer_pack_fixes_20261127.sql` for production DB safety.
* **Remaining:** Run SQL migration on production MySQL (and verify `/blog` & `/blog/innrly-vs-inn-flow` on live after deploy).

---

### 7. Ticket D4 — Aptech Comparison `"Budgeting + forecasting"` (Not Done — Blocked on Vimal)
* **Current State:** `frontend/src/routes/compare.innrly-vs-aptech.tsx` returns `200` and still shows `innrly: true` for `"Budgeting + forecasting"`.
* **Remaining:** Waiting for Vimal to confirm whether Innrly has general budgeting/forecasting or if it should say `No` (`false`) / `"Labor budgets in Innrly Shift"`.

---

### 8. Ticket D7 — Real `BlogPosting` Schema Dates, Image & Author (Done Locally)
* **Files Changed:**
  * `frontend/src/routes/blog.$slug.tsx`: Added `updatedAt` mapping from backend `data.updated_at`, added `formatIsoWithOffset()` (appends `-05:00` ISO-8601 offset), and fixed `image` property bug (`featuredImage || ogImage` instead of `featured_image`).
* **Verification Observed:**
  * `/blog/mpor-explained`: `["2026-05-15T10:00:00-05:00", "2026-10-26T17:39:22-05:00"]`
  * `/blog/smarter-timeclock-system-innrly`: `["2026-04-18T10:00:00-05:00", "2026-10-26T17:39:22-05:00"]`
  * `/blog/exception-based-hotel-back-office-automation`: `["2026-10-19T12:36:02-05:00", "2026-11-25T12:26:47-05:00"]`
  * Local MySQL `blogs` has `0` rows stuck on `2026-08-20`.
* **Remaining:** Deploy updated frontend build to production; if production `blogs` rows still have `created_at = '2026-08-20 10:37:56'`, run `backend/scripts/normalize_remaining_dates.py` on production.

---

### 9. Ticket D16 — Real `lastmod` Dates in `sitemap.xml` (Done Locally)
* **Files Changed:**
  * `frontend/src/routes/sitemap[.]xml.ts`: Replaced single `legalDate = "2026-11-24"` on all static entries with section-specific dates and enabled `dbRow.updated_at` override.
* **Verification Observed:**
  * `/sitemap.xml` returns `200` with `84` URLs distributed across 6 dates: `2026-09-22` (35), `2026-10-26` (32), `2026-10-03` (8), `2026-09-16` (6), `2026-11-25` (2), `2026-10-19` (1).
* **Remaining:** Deploy updated frontend build to production.

---

### 10. Ticket D17 — Mobile Page Speed & Bundle Splitting (Partially Done)
* **Files Changed:**
  * Created `frontend/src/lib/trial-modal-events.ts` and updated callers (`Header.tsx`, `ModuleSpotlightCard.tsx`, `StickyMobileCta.tsx`, `TrialModal.tsx`) so modals/`zod`/`sonner`/`disposable-domains` no longer pull into root entry.
  * Lazy-loaded client overlays in `frontend/src/routes/__root.tsx` and desktop-only `HeroNightAudit` in `frontend/src/routes/index.tsx`.
  * Added `environments.client.build.rollupOptions.output.manualChunks` in `frontend/vite.config.ts`.
* **Verification Observed:**
  * Main client chunk loaded on `/` (`index-BOcukKlD.js`) reduced from **`785.77 kB`** (`index-sacsyg6L.js`) to **`562.45 kB`** (`156.24 kB` gzip).
  * *(Cleanup note: `frontend/dist/client/assets` retains older unreferenced hashed chunks from prior builds; recommend clearing `frontend/dist` before uploading production ZIP).*
* **Remaining:** Run a fresh Lighthouse mobile test against production `https://innrly.com/` and `https://innrly.com/pricing` after deploying to confirm LCP `< 4.0 s`.

---

### 11. Ticket D13 — Duplicate GA4 IDs (Not Done — Blocked on Vimal)
* **Current State:** Frontend loads `G-TJZT02L07P` directly + `GTM-NF2VZN8` (which production audit noted also fires `G-670BJCN7K6`).
* **Remaining:** Wait for Vimal to choose `G-TJZT02L07P` vs `G-670BJCN7K6`, then remove the other.

---

### 12. Extra Local Environment & Media Sync Fixes (Done Locally)
* Updated `backend/.env.local` (`DB_PORT=3306`) to use healthy MySQL 8.4.7 instead of crashed MariaDB (`3307`).
* Synced missing production blog featured images (`blog_1792393412_Exception-BasedHotelAutomation.jpg` and `blog_1790864165_8.jpg`) into `backend/uploads/` — both verified `HTTP 200` on `localhost:3000`.

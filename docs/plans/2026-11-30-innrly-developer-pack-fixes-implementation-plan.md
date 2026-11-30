# INNRLY Developer Pack (Nov 27 Audit) Implementation Plan

**Goal:** Resolve all remaining, partially fixed, and newly discovered issues from the Nov 27, 2026 audit (`Innrly-Developer-Pack-2026-11-27`) across `D:\python project\innrly-git`, verify every fix with exact `curl`/`grep` acceptance checks, and prepare deployment to live `innrly.com` and `app.innrly.com`.

**Architecture:** `innrly.com` runs a TanStack Start / React 19 SSR frontend (`frontend/src`, served in production by Node SSR `frontend/run-server.mjs` behind IIS `web.config`), backed by a Python FastAPI API (`backend/app.py`) and MySQL (`innrly_leads`). Crucially, `/robots.txt` and `/llms.txt` are dynamically served by `run-server.mjs` and FastAPI from `site_settings` in MySQL (falling back to code/static files), while blog post HTML, dates, and SEO overrides live in MySQL (`blogs`, `seo_settings`). `app.innrly.com` is a separate Angular app deployment (`latest-angular-template/frontend`).

**Tech Stack:** React 19, TanStack Start & Router, Vite, Node.js (`run-server.mjs`), IIS (`web.config`), Python FastAPI, MySQL.

---

## Pre-Implementation: Decisions Needed from Vimal / Client

These 4 tickets require confirmation before publishing the final choice (can be prepared in parallel, but wait on confirmation before finalizing):

| Ticket | Question | Options / Default Action |
|---|---|---|
| **D13** | Which GA4 Measurement ID to keep? | `G-TJZT02L07P` (in `frontend/src/lib/analytics.ts` & `scripts.ts`) vs `G-670BJCN7K6` (inside `GTM-NF2VZN8`). **Do not remove either until confirmed.** |
| **D19** | Which package(s) include phone support (`833-311-0777`)? | Currently Professional only (`$299 /property`). Keep as-is unless told otherwise. |
| **D4** | Does Innrly have a budgeting/forecasting module? | Aptech comparison table currently marks Innrly `true`. If no general budgeting module exists, update to `false` (`No`) or `"Labor budgets in Innrly Shift"`. |
| **N1** | Does Innrly have an official X (Twitter) account? | Currently `x.com/innrly` belongs to an unrelated person. Remove everywhere unless an official handle is supplied. |

---

## Phase 1: P0 Immediate Fixes (Code, Static Assets & MySQL)

### Task 1: Remove `x.com/innrly` from Organization Schema & Footer (Ticket N1 · P0)

**Files:**
- Modify: `D:\python project\innrly-git\frontend\src\routes\__root.tsx:180`
- Modify: `D:\python project\innrly-git\frontend\src\components\site\Footer.tsx:86,98`
- Database check: Ensure `site_settings.social_twitter` in MySQL is cleared (`''`) so `Footer.tsx`'s `fetch("/api/settings")` does not re-inject it.

**Steps:**
1. In `frontend/src/routes/__root.tsx`, update the `Organization` JSON-LD `sameAs` array (matching `schema-jsonld-corrections.html` block 1):
   ```ts
   sameAs: [
     "https://www.linkedin.com/company/innrly",
     "https://play.google.com/store/apps/details?id=com.mystic.innrly",
     "https://apps.apple.com/us/app/innrly/id1575666312",
     "https://apps.apple.com/us/app/innrly-shift-team/id6803081220",
   ],
   ```
2. In `frontend/src/components/site/Footer.tsx`:
   - Set default `twitter: ""` in `socials` state and `fetch("/api/settings")` fallback (instead of `"https://x.com/innrly"`).
   - Optionally clear/guard `data.social_twitter` if it contains `x.com/innrly` until Vimal confirms an official X account, and add App Store / Google Play links in the footer if desired per email summary.
3. Update `site_settings` in MySQL so `social_twitter` is empty (`''`).

**Acceptance Check:**
```bash
curl -s https://innrly.com/ | grep -c 'x.com/innrly'   # Expected: 0
```

---

### Task 2: Deploy Final `robots.txt` and `llms.txt` Across Static, SSR, and MySQL (Ticket D11 · P0)

> [!IMPORTANT]
> `frontend/run-server.mjs` (lines 125–158 and 286–291) explicitly bypasses `frontend/public/` for `/robots.txt` and `/llms.txt` and fetches them from `backend/app.py` (`/api/robots-txt` and `/api/llms-txt`), which reads MySQL `site_settings` (`setting_key` = `'robots_txt'`, `'llms_txt'`). Note that the older `apply_developer_pack_fixes_20261125.sql` failed to update `site_settings` because it used wrong column names (`key`/`value` instead of `setting_key`/`setting_value`) and an older `robots.txt` draft. Both MySQL AND code fallbacks must be updated.

**Files & Data:**
- Source files:
  - `Innrly-Developer-Pack-2026-11-27/01-Developer/robots.txt-innrly.com.txt`
  - `Innrly-Developer-Pack-2026-11-27/01-Developer/llms.txt`
- Modify: `D:\python project\innrly-git\frontend\public\robots.txt` (copy from `robots.txt-innrly.com.txt`)
- Modify: `D:\python project\innrly-git\frontend\public\llms.txt` (copy from `llms.txt`)
- Modify: `D:\python project\innrly-git\frontend\src\routes\robots[.]txt.ts` (align header/comment fallback with `robots.txt-innrly.com.txt`)
- Modify: `D:\python project\innrly-git\frontend\src\routes\llms[.]txt.ts` (update hardcoded fallback markdown to match the new `llms.txt`, removing `/solutions/labor-workforce` and `llmstxtgenerate`)
- Modify: `D:\python project\innrly-git\frontend\run-server.mjs:140` (update fallback robots string)
- Database (`innrly_leads.site_settings`): Update rows where `setting_key IN ('robots_txt', 'llms_txt')` with the exact UTF-8 contents of `robots.txt-innrly.com.txt` and `llms.txt`.

**Acceptance Check:**
```bash
curl -s https://innrly.com/robots.txt | grep -c 'GPTBot'          # Expected: >= 1
curl -s https://innrly.com/llms.txt | grep -c 'llmstxtgenerate'   # Expected: 0
curl -s https://innrly.com/llms.txt | grep -c '4276 Hwy 51'       # Expected: >= 1
```

---

### Task 3: Fix 2 Broken Blog Links in Content & Database (Ticket D1 · P0)

**Pages Affected:**
- `/blog/exception-based-hotel-back-office-automation` (`href="../blog/ota-reconciliation"` → 404)
- `/blog/select-service-revenue-protection` (`href="Select-Service%20Hotels"` → 404)

**Steps:**
1. Search all blog HTML/seed files and the live `innrly_leads.blogs` table for `ota-reconciliation"` and `Select-Service%20` (and `Select-Service Hotels`).
2. Run a verified SQL migration script against MySQL:
   ```sql
   UPDATE blogs
   SET content = REPLACE(content, 'href="../blog/ota-reconciliation"', 'href="/blog/ota-reconciliation-guide"')
   WHERE content LIKE '%../blog/ota-reconciliation%';

   UPDATE blogs
   SET content = REPLACE(content, 'href="Select-Service%20Hotels"', 'href="/industries/select-service"')
   WHERE content LIKE '%Select-Service%20Hotels%';

   UPDATE blogs
   SET content = REPLACE(content, 'href="Select-Service Hotels"', 'href="/industries/select-service"')
   WHERE content LIKE '%Select-Service Hotels%';
   ```
3. Keep the safety-net 301 redirects already present in `frontend/run-server.mjs:66-69`.

**Acceptance Check:**
```bash
curl -s https://innrly.com/blog/exception-based-hotel-back-office-automation | grep -c 'ota-reconciliation"'  # Expected: 0
curl -s https://innrly.com/blog/select-service-revenue-protection | grep -c 'Select-Service%20'            # Expected: 0
```

---

### Task 4: Block Indexing & Serve `robots.txt` on `app.innrly.com` (Ticket D10 · P0)

> [!NOTE]
> The client app at `app.innrly.com` is the Angular application (e.g., `d:\angular-projects\latest-angular-template\frontend` / `live-angular-template-git`). Currently IIS rewrites `/robots.txt` to `index.html` and returns `text/html`.

**Files (in the Angular app & its IIS deployment):**
- Add `robots.txt` to `frontend/public/robots.txt` (or `angular.json` assets) using the exact contents of `robots.txt-app.innrly.com.txt`:
  ```text
  User-agent: *
  Allow: /$
  Allow: /signin$
  Allow: /login$
  Disallow: /
  ```
- Modify Angular `frontend/src/index.html` to include:
  ```html
  <meta name="robots" content="noindex, nofollow" />
  ```
- Update `app.innrly.com` IIS `web.config`:
  1. Ensure static file MIME mapping for `.txt` (`text/plain`).
  2. Add `<add input="{REQUEST_FILENAME}" matchType="IsFile" negate="true" />` in the Angular SPA rewrite rule so `/robots.txt` is NOT rewritten to `index.html`.
  3. Add response header to every `app.innrly.com` response:
     ```xml
     <httpProtocol>
       <customHeaders>
         <add name="X-Robots-Tag" value="noindex, nofollow" />
       </customHeaders>
     </httpProtocol>
     ```

**Acceptance Check:**
```bash
curl -sI https://app.innrly.com/robots.txt | grep -i content-type    # Expected: text/plain
curl -sI https://app.innrly.com/ | grep -i x-robots-tag             # Expected: noindex, nofollow
```

---

## Phase 2: P1 Navigation, Comparison & Related Links

### Task 5: Fix "Related Reading" Cards Linking to `/solutions/labor-workforce` (Ticket D14 · P1)

**Files:**
- Modify: `D:\python project\innrly-git\frontend\src\routes\blog.$slug.tsx:818-822,854-857,888-891,910-916`

**Steps:**
1. In `RELATED_BY_SLUG` inside `blog.$slug.tsx`:
   - Remove `{ to: "/solutions/labor-workforce", ... }` from `"hotel-labor-cost-percentage"`, `"mpor-explained"`, and `"labor-cost-blind-spots"`, replacing it with a non-redirecting live page (e.g., `{ to: "/solutions/business-intelligence", label: "Business Intelligence", kind: "Solution" }` or `{ to: "/roi-calculator", label: "Calculate labor savings", kind: "Guide" }`), keeping `/solutions/innrly-shift`.
2. In `getRelatedLinks()` fallback for labor/shift/timeclock/mpor/housekeeping posts (line 913):
   - Replace `{ to: "/solutions/labor-workforce", ... }` with `{ to: "/blog/hotel-labor-cost-percentage", label: "Hotel labor cost guide", kind: "Guide" }` (or `/roi-calculator`).
3. **Do NOT remove** the 301 redirect `/solutions/labor-workforce` -> `/solutions/innrly-shift` in `run-server.mjs` / `web.config`.

**Acceptance Check:**
```bash
for p in mpor-explained hotel-labor-cost-percentage labor-cost-blind-spots smarter-timeclock-system-innrly; do
  curl -s https://innrly.com/blog/$p | grep -c 'labor-workforce'
done
# Expected: all 0
```

---

### Task 6: Repoint `/compare/innrly-vs-inn-flow` Links (Ticket N2 · P2)

**Files:**
- Inspect/Update: `D:\python project\innrly-git\frontend\src\**` and MySQL `innrly_leads.blogs` (`content`) for any `href="/compare/innrly-vs-inn-flow"` or `<Link to="/compare/innrly-vs-inn-flow">`.

**Steps:**
1. Query `blogs` in MySQL and check `/blog` index/cards for any links to `/compare/innrly-vs-inn-flow`.
2. Update those links to `/blog/innrly-vs-inn-flow`.
3. **Keep** the 301 redirect from `/compare/innrly-vs-inn-flow` -> `/integrations/inn-flow` in `run-server.mjs` until GSC data is reviewed.

**Acceptance Check:**
```bash
curl -s https://innrly.com/blog | grep -c 'compare/innrly-vs-inn-flow'                 # Expected: 0
curl -s https://innrly.com/blog/innrly-vs-inn-flow | grep -c 'compare/innrly-vs-inn-flow' # Expected: 0
```

---

### Task 7: Confirm & Update Aptech Comparison Claim (Ticket D4 · P1, Pending Vimal Decision)

**Files:**
- Modify: `D:\python project\innrly-git\frontend\src\routes\compare.innrly-vs-aptech.tsx:118-122`

**Steps:**
- Confirm with Vimal whether Innrly offers Budgeting + Forecasting.
- If no general module exists, change row:
  ```tsx
  {
    feature: "Budgeting + forecasting",
    innrly: false, // or "Labor budgets in Innrly Shift" if confirmed
    competitor: "Targetvue (separate license)",
  }
  ```

---

## Phase 3: P1 Dynamic Schema Dates & Sitemap `lastmod`

### Task 8: Real Dates & Authors in `BlogPosting` Schema (Ticket D7 · P1)

**Files:**
- Modify: `D:\python project\innrly-git\frontend\src\routes\blog.$slug.tsx:715-720`
- Database (`innrly_leads.blogs`): Audit `date`/`created_at`, `updated_at`, and `author` for the 31 posts currently sharing `2026-08-20T10:37:56`.

**Steps:**
1. Create a helper `formatIsoWithOffset(dateInput: string)` in `blog.$slug.tsx` so `datePublished` and `dateModified` always include timezone offset (`-05:00` or `-06:00`, per `schema-jsonld-corrections.html` block 2) rather than bare timestamps without offset.
2. Inspect MySQL `blogs` table to restore/assign genuine `created_at` (first publish) and `updated_at` (last content edit) dates and verify `author` names are named `Person` values (defaulting to a real named author or `"Vimal ..."` / `"The Innrly Team"` as approved).
3. Ensure blog editing endpoints in `backend/app.py` update `updated_at` only on actual content edits.

**Acceptance Check:**
```bash
curl -s https://innrly.com/blog/mpor-explained | grep -o '"date[A-Za-z]*":"[^"]*"'
# Expected: real dates with timezone offset, differing when a post has been edited
```

---

### Task 9: Real `lastmod` Dates in `sitemap.xml` (Ticket D16 · P1)

**Files:**
- Modify: `D:\python project\innrly-git\frontend\src\routes\sitemap[.]xml.ts:15-120`

**Steps:**
1. Stop stamping all unchanged static URLs with a single blanket `legalDate = "2026-11-24"`. Use per-page real edit dates (from `dbRow.updated_at` in `seo_settings` or verified page-specific `lastmod` dates in `defaultEntries`) so unedited pages keep their true `lastmod` across future deployments.
2. For dynamic blog entries (`blogs.forEach`), prefer `b.updated_at` / `b.created_at` synced with Task 8 so posts do not all share deploy dates (`2026-11-24` or `2026-10-29`).

---

## Phase 4: P2 Analytics & Mobile Speed Optimization

### Task 10: Deduplicate GA4 IDs (Ticket D13 · P2, Blocked on Vimal Decision)

**Files:**
- Modify: `D:\python project\innrly-git\frontend\src\lib\analytics.ts:37`
- Modify: `D:\python project\innrly-git\frontend\src\lib\scripts.ts:10`
- MySQL `site_settings` / `seo_settings` scripts & GTM container (`GTM-NF2VZN8`)

**Steps:**
1. **Wait for Vimal** to decide between `G-TJZT02L07P` and `G-670BJCN7K6`.
2. Remove the unused ID either from `scripts.ts`/`analytics.ts` (direct `gtag`) OR from GTM container `GTM-NF2VZN8` so only **one** `page_view` fires per route load.

---

### Task 11: Mobile Speed & Bundle Optimization — LCP < 4s (Ticket D17 · P2)

**Files:**
- Inspect/Modify: `D:\python project\innrly-git\frontend\vite.config.ts`
- Inspect/Modify: `D:\python project\innrly-git\frontend\src\routes\__root.tsx` & heavy route components (e.g., `control-hub.*` pulling `@tinymce/tinymce-react`, `recharts`, `@dnd-kit/*`).

**Steps:**
1. Inspect Vite build output (`npm run build` in `frontend/`) to identify why the main client chunk (`index-*.js`) is ~786 KB (likely eager imports of `recharts`, `@tinymce/tinymce-react`, `@dnd-kit`, or all static blog/SEO dictionaries in `__root.tsx` or `seo.ts`).
2. Lazy-load heavy admin/editor libraries (`@tinymce/tinymce-react`, `@dnd-kit`, `recharts`) using `React.lazy()` / dynamic imports so marketing pages (`/`, `/pricing`) never download control-hub JS.
3. Configure `build.rollupOptions.output.manualChunks` in `vite.config.ts` if appropriate and verify prerendered SSR HTML delivers the hero H1 immediately without JS blocking FCP/LCP.
4. Defer analytics/GTM injection until after initial hydration / idle (`requestIdleCallback` or `afterInteractive`).

**Acceptance Check:**
- Build `frontend/` and confirm main homepage JS chunk drops well below 785 KB.
- Run Lighthouse mobile audit on `/` and `/pricing`: confirm LCP `< 4.0s`.

---

## Execution Order Summary

1. **Immediate code changes (no blocker):** Task 1 (N1), Task 2 (D11), Task 5 (D14), Task 6 (N2), Task 8 & 9 code helpers (D7/D16).
2. **Immediate database SQL fixes:** Task 1 (`social_twitter`), Task 2 (`robots_txt`, `llms_txt` in `site_settings`), Task 3 (D1 broken blog `href`s), Task 8 (`blogs` dates).
3. **Angular / IIS change (`app.innrly.com`):** Task 4 (D10).
4. **Performance profiling & bundling:** Task 11 (D17).
5. **Post-confirmation updates:** Task 7 (D4), Task 10 (D13), D19 verification.
6. **Final Verification:** Rebuild SSR app (`npm run build`), run all `curl`/`grep` checks from `Dev-Ticket-Checklist-2026-11-27.xlsx`, and mark checklist items Done.

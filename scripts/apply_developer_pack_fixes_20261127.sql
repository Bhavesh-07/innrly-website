-- =============================================================================
-- Innrly Production Database Migration: Developer Pack Fixes (2026-11-27)
-- Covers N1, D1, D11, D14, N2 against innrly_leads (MySQL)
-- =============================================================================

USE innrly_leads;

-- N1: Remove unrelated personal x.com/innrly handle from footer site settings
UPDATE site_settings
SET setting_value = ''
WHERE setting_key = 'social_twitter' AND setting_value LIKE '%x.com/innrly%';

-- D11: Deploy final robots_txt and llms_txt into site_settings (correct column names)
INSERT INTO site_settings (setting_key, setting_value)
VALUES ('robots_txt', '# robots.txt for https://innrly.com
# Final, re-issued November 27, 2026 (still not deployed as of Nov 27). Policy: the public marketing site is open to search engines
# and AI assistants so Innrly can be found and cited. Private areas stay blocked.

User-agent: *
Allow: /
Disallow: /control-hub
Disallow: /control-hub/
Disallow: /api/admin/

# AI search and answer engines: explicitly allowed (these power ChatGPT search,
# Claude, Perplexity, Copilot/Bing and Apple answers that cite websites).
User-agent: OAI-SearchBot
User-agent: ChatGPT-User
User-agent: Claude-SearchBot
User-agent: Claude-User
User-agent: PerplexityBot
User-agent: Perplexity-User
User-agent: Bingbot
User-agent: Applebot
User-agent: DuckAssistBot
Allow: /
Disallow: /control-hub
Disallow: /control-hub/
Disallow: /api/admin/

# AI model-training crawlers: ALLOW (confirmed by Vimal).
User-agent: GPTBot
User-agent: ClaudeBot
User-agent: Google-Extended
User-agent: Applebot-Extended
User-agent: CCBot
User-agent: Meta-ExternalAgent
Allow: /
Disallow: /control-hub
Disallow: /control-hub/
Disallow: /api/admin/

Sitemap: https://innrly.com/sitemap.xml
')
ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value);

INSERT INTO site_settings (setting_key, setting_value)
VALUES ('llms_txt', '# Innrly

> Innrly is hotel back-office software for owners, management companies and multi-property operators. It automates the night audit pack, OTA, bank and credit card reconciliation, and vendor invoice capture and GL coding, then syncs to the accounting system the hotel already uses (M3, QuickBooks Online, Sage Intacct). An optional module, Innrly Shift, covers labor scheduling, a Face-ID TimeClock, housekeeping productivity (MPOR) and payroll export. Innrly was built inside Q Hotels Management''s own hotels starting in 2007, released to other operators in 2023, and runs at 200+ properties.

Key facts (from https://innrly.com/pricing, checked 2026-11-27):
- Starter: $199 per property per month. Professional: $299 per property per month. One-time setup fee $299 on monthly plans, waived on annual plans; annual billing saves 25%.
- 90-day free trial, no credit card. Unlimited users. Onboarding included; typical go-live is 2–4 weeks.
- Innrly Shift add-on: $149/month per property. Innrly Pay (virtual cards and ACH): free with annual Professional.
- Accounting integration and A/P automation are included in Professional.
- Innrly is not a PMS and not a general ledger. It works with the hotel''s existing PMS and accounting system.
- M3 Associate Partner (announced by M3 on 2026-09-29).
- Official address: 4276 Hwy 51, LaPlace, LA 70068, United States.
- Contact: contact@innrly.com, sales@innrly.com.
- Hotel Effectiveness (an Actabl product) is a competitor, not an Innrly integration.

## Product
- [Pricing](https://innrly.com/pricing): Plans, add-ons and the 90-day free trial.
- [Features](https://innrly.com/features): All modules on one page.
- [Hotel back-office automation](https://innrly.com/hotel-back-office-automation): Overview of the full back-office platform.
- [Night audit automation](https://innrly.com/solutions/operations-automation): Night Audit+, overnight OTA, bank and card reconciliation, invoice auto-pull.
- [Hotel reconciliation](https://innrly.com/solutions/reconciliation): PMS, bank, card and OTA matching.
- [Accounting reconciliation for controllers](https://innrly.com/solutions/financial-control): Exception-based financial control across properties.
- [Hotel AP automation and Innrly Pay](https://innrly.com/solutions/innrly-pay): Invoice capture, approvals, virtual cards and ACH.
- [Expense entries](https://innrly.com/solutions/expense-entries): Record once, sync to the GL.
- [Labor management: Innrly Shift](https://innrly.com/solutions/innrly-shift): Scheduling, TimeClock, MPOR, payroll export.
- [Business intelligence](https://innrly.com/solutions/business-intelligence): Portfolio dashboards and STR benchmarking.
- [Document Vault](https://innrly.com/solutions/document-vault): Night audit packs and invoices filed by date.
- [Accountability Pack](https://innrly.com/services/accountability-pack): Done-for-you back-office services.

## Integrations
- [All integrations](https://innrly.com/integrations)
- [M3](https://innrly.com/integrations/m3): Push-only; GL-coded invoices into M3.
- [QuickBooks](https://innrly.com/integrations/quickbooks): Two-way sync with QuickBooks Online.
- [Sage Intacct](https://innrly.com/integrations/sage-intacct)
- [Inn-Flow](https://innrly.com/integrations/inn-flow)
- [Oracle Opera](https://innrly.com/integrations/opera)
- [Cloudbeds](https://innrly.com/integrations/cloudbeds)
- [Mews](https://innrly.com/integrations/mews)

## Who it is for
- [Select-service hotels](https://innrly.com/industries/select-service)
- [Full-service hotels](https://innrly.com/industries/full-service)
- [Extended-stay hotels](https://innrly.com/industries/extended-stay)

## Comparisons
- [All comparisons](https://innrly.com/compare)
- [Innrly vs Actabl](https://innrly.com/compare/innrly-vs-actabl)
- [Innrly vs Otelier](https://innrly.com/compare/innrly-vs-otelier)
- [Innrly vs Hotel Effectiveness](https://innrly.com/compare/innrly-vs-hotel-effectiveness)
- [Innrly vs Aptech](https://innrly.com/compare/innrly-vs-aptech)
- [Innrly vs Nimble Property](https://innrly.com/compare/innrly-vs-nimble)
- [Innrly vs ProfitSage](https://innrly.com/compare/innrly-vs-profitsage)

## Guides
- [Best hotel accounting software (2026)](https://innrly.com/blog/best-hotel-accounting-software)
- [Hotel night audit software buyer''s guide](https://innrly.com/blog/hotel-night-audit-software-guide)
- [QuickBooks for hotels: limits and what to do](https://innrly.com/blog/quickbooks-for-hotels-limits)
- [Hotel back-office automation: complete guide](https://innrly.com/blog/hotel-back-office-automation)
- [Night audit automation](https://innrly.com/blog/night-audit-automation)
- [OTA reconciliation guide](https://innrly.com/blog/ota-reconciliation-guide)
- [Hotel AP automation](https://innrly.com/blog/ap-automation-hotels)
- [Hotel labor cost percentage](https://innrly.com/blog/hotel-labor-cost-percentage)
- [MPOR explained](https://innrly.com/blog/mpor-explained)
- [Innrly joins M3''s partner ecosystem](https://innrly.com/blog/innrly-joins-m3-partner-ecosystem-hotel-accounting-automation)
- [Glossary](https://innrly.com/glossary)

## Company
- [About](https://innrly.com/about)
- [Security](https://innrly.com/security)
- [Contact and demo](https://innrly.com/contact)
')
ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value);

-- D1: Fix 2 broken relative links inside blog post HTML content
UPDATE blogs
SET content = REPLACE(content, 'href="../blog/ota-reconciliation"', 'href="/blog/ota-reconciliation-guide"')
WHERE content LIKE '%../blog/ota-reconciliation%';

UPDATE blogs
SET content = REPLACE(content, '/blog/ota-reconciliation"', '/blog/ota-reconciliation-guide"')
WHERE content LIKE '%/blog/ota-reconciliation"%';

UPDATE blogs
SET content = REPLACE(content, 'href="Select-Service%20Hotels"', 'href="/industries/select-service"')
WHERE content LIKE '%Select-Service%20Hotels%';

UPDATE blogs
SET content = REPLACE(content, 'href="Select-Service Hotels"', 'href="/industries/select-service"')
WHERE content LIKE '%Select-Service Hotels%';

-- N2: Point links to /compare/innrly-vs-inn-flow at /blog/innrly-vs-inn-flow for now
UPDATE blogs
SET content = REPLACE(content, '/compare/innrly-vs-inn-flow', '/blog/innrly-vs-inn-flow')
WHERE content LIKE '%/compare/innrly-vs-inn-flow%';

-- D14: Ensure no blog body links internally to /solutions/labor-workforce
UPDATE blogs
SET content = REPLACE(content, '/solutions/labor-workforce', '/solutions/innrly-shift')
WHERE content LIKE '%/solutions/labor-workforce%';

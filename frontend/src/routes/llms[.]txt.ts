import { createFileRoute } from "@tanstack/react-router";

export const Route = createFileRoute("/llms.txt")({
  server: {
    handlers: {
      GET: async () => {
        let content = `# Innrly

> Innrly is hotel back-office software for owners, management companies and multi-property operators. It automates the night audit pack, OTA, bank and credit card reconciliation, and vendor invoice capture and GL coding, then syncs to the accounting system the hotel already uses (M3, QuickBooks Online, Sage Intacct). An optional module, Innrly Shift, covers labor scheduling, a Face-ID TimeClock, housekeeping productivity (MPOR) and payroll export. Innrly was built inside Q Hotels Management's own hotels starting in 2007, released to other operators in 2023, and runs at 200+ properties.

Key facts (from https://innrly.com/pricing, checked 2026-11-27):
- Starter: $199 per property per month. Professional: $299 per property per month. One-time setup fee $299 on monthly plans, waived on annual plans; annual billing saves 25%.
- 90-day free trial, no credit card. Unlimited users. Onboarding included; typical go-live is 2–4 weeks.
- Innrly Shift add-on: $149/month per property. Innrly Pay (virtual cards and ACH): free with annual Professional.
- Accounting integration and A/P automation are included in Professional.
- Innrly is not a PMS and not a general ledger. It works with the hotel's existing PMS and accounting system.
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
- [Hotel night audit software buyer's guide](https://innrly.com/blog/hotel-night-audit-software-guide)
- [QuickBooks for hotels: limits and what to do](https://innrly.com/blog/quickbooks-for-hotels-limits)
- [Hotel back-office automation: complete guide](https://innrly.com/blog/hotel-back-office-automation)
- [Night audit automation](https://innrly.com/blog/night-audit-automation)
- [OTA reconciliation guide](https://innrly.com/blog/ota-reconciliation-guide)
- [Hotel AP automation](https://innrly.com/blog/ap-automation-hotels)
- [Hotel labor cost percentage](https://innrly.com/blog/hotel-labor-cost-percentage)
- [MPOR explained](https://innrly.com/blog/mpor-explained)
- [Innrly joins M3's partner ecosystem](https://innrly.com/blog/innrly-joins-m3-partner-ecosystem-hotel-accounting-automation)
- [Glossary](https://innrly.com/glossary)

## Company
- [About](https://innrly.com/about)
- [Security](https://innrly.com/security)
- [Contact and demo](https://innrly.com/contact)
`;

        try {
          const backendUrl = process.env.BACKEND_URL || "http://127.0.0.1:8005";
          const res = await fetch(`${backendUrl}/api/llms-txt`);
          if (res.ok) {
            const data = await res.json();
            if (data && data.llms_txt && data.llms_txt.trim().length > 100) {
              content = data.llms_txt;
            }
          }
        } catch (e) {
          // Fallback to default
        }

        return new Response(content, {
          headers: {
            "Content-Type": "text/plain; charset=utf-8",
            "Cache-Control": "public, max-age=3600",
          },
        });
      },
    },
  },
});

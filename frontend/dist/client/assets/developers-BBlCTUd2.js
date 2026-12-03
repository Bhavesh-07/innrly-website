import{V as e,gn as t,qt as n,r}from"./vendor-icons-CqClVQhW.js";import{k as i}from"./vendor-radix-CmWJKan7.js";import{i as a,r as o,t as s}from"./Section-DsdeojRD.js";var c=i(),l=[{icon:t,t:`REST API`,b:`Read-and-write access to properties, invoices, GL entries, labor records, and reconciliation results. OAuth 2 authentication.`},{icon:r,t:`Webhooks`,b:`Real-time events for invoice posted, reconciliation cleared, exception flagged, and payroll exported. Signed payloads, retries built in.`},{icon:e,t:`Partner integrations`,b:`Pre-built connectors to PMSs, accounting, payroll, and banking. Want to be in the catalog? Talk to us.`},{icon:n,t:`Documentation`,b:`API reference, webhook signatures, rate limits, and code samples — available to active accounts and partners.`}];function u(){return(0,c.jsxs)(`div`,{className:`bg-background`,children:[(0,c.jsxs)(`section`,{className:`relative overflow-hidden`,children:[(0,c.jsx)(`div`,{className:`absolute inset-0 bg-hero opacity-90`,"aria-hidden":!0}),(0,c.jsxs)(`div`,{className:`relative mx-auto max-w-4xl px-4 py-20 text-center sm:px-6 lg:px-8`,children:[(0,c.jsx)(`p`,{className:`text-xs font-semibold uppercase tracking-widest text-accent`,children:`Developers`}),(0,c.jsxs)(`h1`,{className:`mt-4 text-4xl font-bold text-foreground sm:text-5xl`,children:[`Build on the `,(0,c.jsx)(`span`,{className:`text-gradient`,children:`hotel back-office`}),` platform.`]}),(0,c.jsx)(`p`,{className:`mt-4 text-lg text-muted-foreground`,children:`Innrly exposes secure REST APIs and webhooks for hotel data — invoices, GL, labor, reservations, and reconciliation. Built for portfolios, accounting partners, and integrators.`})]})]}),(0,c.jsxs)(o,{children:[(0,c.jsx)(a,{eyebrow:`What's available`,title:`APIs, webhooks, and partner tooling.`}),(0,c.jsx)(`div`,{className:`mt-10 grid gap-6 md:grid-cols-2`,children:l.map(e=>(0,c.jsxs)(`div`,{className:`aurora-card rounded-2xl p-6`,children:[(0,c.jsx)(`div`,{className:`inline-flex h-10 w-10 items-center justify-center rounded-lg bg-cta`,children:(0,c.jsx)(e.icon,{className:`h-5 w-5 text-primary-foreground`,"aria-hidden":!0})}),(0,c.jsx)(`h3`,{className:`mt-4 text-lg font-semibold text-foreground`,children:e.t}),(0,c.jsx)(`p`,{className:`mt-2 text-sm text-muted-foreground`,children:e.b})]},e.t))})]}),(0,c.jsx)(o,{className:`py-12`,children:(0,c.jsxs)(`div`,{className:`aurora-card rounded-2xl p-8`,children:[(0,c.jsx)(`p`,{className:`text-xs font-semibold uppercase tracking-widest text-accent`,children:`Sample · Webhook payload`}),(0,c.jsx)(`pre`,{className:`mt-4 overflow-x-auto rounded-lg border border-border/60 bg-background/50 p-4 text-xs leading-relaxed text-foreground`,children:`POST https://your-app.example.com/innrly
Content-Type: application/json
X-Innrly-Signature: t=1733191800,v1=ad34f8b1c2e9...

{
  "event": "invoice.posted",
  "id": "evt_01HXYZABC123",
  "created_at": "2026-06-08T14:22:11Z",
  "data": {
    "id": "inv_01HXYZ...",
    "property_id": "prop_chi_riv",
    "vendor": "Sysco",
    "total": 4821.55,
    "gl_account": "5101 - F&B Cost",
    "approved_by": "controller@portfolio.com",
    "posted_to": "quickbooks_online"
  }
}`}),(0,c.jsx)(`p`,{className:`mt-6 text-xs font-semibold uppercase tracking-widest text-accent`,children:`Expected response`}),(0,c.jsx)(`pre`,{className:`mt-3 overflow-x-auto rounded-lg border border-border/60 bg-background/50 p-4 text-xs leading-relaxed text-foreground`,children:`HTTP/1.1 200 OK
Content-Type: application/json

{ "received": true }`}),(0,c.jsx)(`p`,{className:`mt-2 text-xs text-muted-foreground`,children:`Respond with 2xx within 10 seconds. Non-2xx or timeouts trigger automatic retry with exponential backoff for up to 24 hours.`}),(0,c.jsx)(`p`,{className:`mt-6 text-xs font-semibold uppercase tracking-widest text-accent`,children:`Verify the signature`}),(0,c.jsx)(`pre`,{className:`mt-3 overflow-x-auto rounded-lg border border-border/60 bg-background/50 p-4 text-xs leading-relaxed text-foreground`,children:`import crypto from "crypto";

// Header format: t=<unix-ts>,v1=<hex-hmac>
// Signed payload: "<t>.<raw request body>"  using HMAC-SHA256
export function verifyInnrlySignature(
  header: string,
  rawBody: string,
  secret: string,
  toleranceSec = 300,
): boolean {
  const parts = Object.fromEntries(
    header.split(",").map((p) => p.split("=") as [string, string]),
  );
  const t = Number(parts.t);
  if (!t || Math.abs(Date.now() / 1000 - t) > toleranceSec) return false;

  const expected = crypto
    .createHmac("sha256", secret)
    .update(\`\${t}.\${rawBody}\`)
    .digest("hex");

  const a = Buffer.from(expected, "hex");
  const b = Buffer.from(parts.v1 ?? "", "hex");
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}`}),(0,c.jsx)(`p`,{className:`mt-2 text-xs text-muted-foreground`,children:`Always verify against the raw request body — JSON-stringifying after parse will break the HMAC. Rotate webhook secrets from the partner dashboard; both old and new secrets verify for 24 hours after rotation.`})]})}),(0,c.jsx)(s,{title:`Building on Innrly?`,subtitle:`API access is provisioned per account and per partner. Tell us what you're building — we'll get you keys and documentation.`,primary:{to:`/contact`,label:`Request API access`},secondary:{to:`/integrations`,label:`Browse integrations`}})]})}export{u as component};
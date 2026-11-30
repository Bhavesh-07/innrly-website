import { createFileRoute } from "@tanstack/react-router";

interface SitemapEntry {
  path: string;
  changefreq?: "always" | "hourly" | "daily" | "weekly" | "monthly" | "yearly" | "never" | string;
  priority?: string;
  lastmod?: string;
}

export const Route = createFileRoute("/sitemap.xml")({
  server: {
    handlers: {
      GET: async () => {
        const base = (process.env.SITE_URL || "https://innrly.com").replace(/\/+$/, "");
        const coreDate = "2026-11-27";
        const solutionDate = "2026-11-24";
        const integrationDate = "2026-10-20";
        const industryDate = "2026-10-15";
        const caseStudyDate = "2026-09-10";
        const legalDate = "2026-06-15";

        // Default static marketing entries (blogs are dynamically loaded from DB)
        const defaultEntries: SitemapEntry[] = [
          // Core Marketing Pages
          { path: "/", changefreq: "weekly", priority: "1.0", lastmod: coreDate },
          { path: "/features", changefreq: "monthly", priority: "0.9", lastmod: solutionDate },
          { path: "/pricing", changefreq: "monthly", priority: "0.9", lastmod: coreDate },
          { path: "/contact", changefreq: "monthly", priority: "0.9", lastmod: coreDate },
          { path: "/onboarding", changefreq: "monthly", priority: "0.9", lastmod: solutionDate },
          { path: "/about", changefreq: "monthly", priority: "0.7", lastmod: caseStudyDate },
          { path: "/security", changefreq: "monthly", priority: "0.7", lastmod: caseStudyDate },
          { path: "/developers", changefreq: "monthly", priority: "0.6", lastmod: integrationDate },
          { path: "/roi-calculator", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },
          { path: "/hotel-back-office-automation", changefreq: "monthly", priority: "0.85", lastmod: solutionDate },
          { path: "/case-studies", changefreq: "monthly", priority: "0.8", lastmod: caseStudyDate },
          { path: "/blog", changefreq: "weekly", priority: "0.8", lastmod: coreDate },

          // Comparison Pages
          { path: "/compare", changefreq: "monthly", priority: "0.7", lastmod: solutionDate },
          { path: "/compare/innrly-vs-otelier", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },
          { path: "/compare/innrly-vs-nimble", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },
          { path: "/compare/innrly-vs-aptech", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },
          { path: "/compare/innrly-vs-profitsage", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },
          { path: "/compare/innrly-vs-actabl", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },
          { path: "/compare/innrly-vs-hotel-effectiveness", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },

          // Solutions
          { path: "/solutions/document-vault", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },
          { path: "/solutions/expense-entries", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },
          { path: "/solutions/business-intelligence", changefreq: "monthly", priority: "0.85", lastmod: solutionDate },
          { path: "/solutions/financial-control", changefreq: "monthly", priority: "0.85", lastmod: solutionDate },
          { path: "/solutions/operations-automation", changefreq: "monthly", priority: "0.85", lastmod: solutionDate },
          { path: "/solutions/innrly-pay", changefreq: "monthly", priority: "0.85", lastmod: solutionDate },
          { path: "/solutions/innrly-shift", changefreq: "monthly", priority: "0.85", lastmod: solutionDate },
          { path: "/solutions/reconciliation", changefreq: "monthly", priority: "0.9", lastmod: solutionDate },

          // Services
          { path: "/services/accountability-pack", changefreq: "monthly", priority: "0.8", lastmod: solutionDate },

          // Integrations
          { path: "/integrations", changefreq: "monthly", priority: "0.85", lastmod: solutionDate },
          { path: "/integrations/m3", changefreq: "monthly", priority: "0.9", lastmod: integrationDate },
          { path: "/integrations/quickbooks", changefreq: "monthly", priority: "0.9", lastmod: integrationDate },
          { path: "/integrations/sage-intacct", changefreq: "monthly", priority: "0.8", lastmod: integrationDate },
          { path: "/integrations/inn-flow", changefreq: "monthly", priority: "0.9", lastmod: integrationDate },
          { path: "/integrations/opera", changefreq: "monthly", priority: "0.85", lastmod: integrationDate },
          { path: "/integrations/cloudbeds", changefreq: "monthly", priority: "0.8", lastmod: integrationDate },
          { path: "/integrations/mews", changefreq: "monthly", priority: "0.8", lastmod: integrationDate },

          // Industries
          { path: "/industries/select-service", changefreq: "monthly", priority: "0.8", lastmod: industryDate },
          { path: "/industries/full-service", changefreq: "monthly", priority: "0.8", lastmod: industryDate },
          { path: "/industries/extended-stay", changefreq: "monthly", priority: "0.8", lastmod: industryDate },

          // Case Studies
          { path: "/case-studies/midwest-portfolio", changefreq: "yearly", priority: "0.75", lastmod: caseStudyDate },
          { path: "/case-studies/urban-full-service", changefreq: "yearly", priority: "0.75", lastmod: caseStudyDate },
          { path: "/case-studies/hilton-management-company", changefreq: "yearly", priority: "0.75", lastmod: caseStudyDate },
          { path: "/case-studies/extended-stay-portfolio", changefreq: "yearly", priority: "0.75", lastmod: caseStudyDate },
          { path: "/case-studies/boutique-group", changefreq: "yearly", priority: "0.75", lastmod: caseStudyDate },

          // Glossary
          { path: "/glossary", changefreq: "monthly", priority: "0.7", lastmod: industryDate },

          // Legal
          { path: "/legal/privacy", changefreq: "yearly", priority: "0.3", lastmod: legalDate },
          { path: "/legal/terms", changefreq: "yearly", priority: "0.3", lastmod: legalDate },
          { path: "/legal/subscription", changefreq: "yearly", priority: "0.4", lastmod: legalDate },
          { path: "/legal/security", changefreq: "yearly", priority: "0.4", lastmod: legalDate },
          { path: "/legal/cookies", changefreq: "yearly", priority: "0.3", lastmod: legalDate },
          { path: "/legal/accessibility", changefreq: "yearly", priority: "0.3", lastmod: legalDate },
        ];

        const entryMap = new Map<string, SitemapEntry>();

        try {
          const backendUrl = process.env.BACKEND_URL || "http://127.0.0.1:8005";
          const res = await fetch(`${backendUrl}/api/sitemap-entries`);
          if (res.ok) {
            const data = await res.json();
            const seoMap = data.seo_map || {};
            const blogs = data.blogs || [];

            // 1. Process static pages with DB overrides
            defaultEntries.forEach((entry) => {
              const dbRow = seoMap[entry.path];
              // If DB row exists and in_sitemap is false (0 or false), exclude
              if (dbRow && (dbRow.in_sitemap === 0 || dbRow.in_sitemap === false)) {
                return; // Excluded by admin
              }

              entryMap.set(entry.path, {
                path: entry.path,
                changefreq: (dbRow && dbRow.changefreq) || entry.changefreq,
                priority: (dbRow && dbRow.priority) || entry.priority,
                lastmod: (dbRow && dbRow.updated_at) ? String(dbRow.updated_at).slice(0, 10) : (entry.lastmod || legalDate)
              });
            });

            // 2. Process dynamic blogs from database
            blogs.forEach((b: any) => {
              if (b.in_sitemap === 0 || b.in_sitemap === false) {
                return; // Excluded by admin
              }
              const lastmod = b.updated_at ? String(b.updated_at).slice(0, 10) : (b.created_at ? String(b.created_at).slice(0, 10) : legalDate);
              const blogPath = `/blog/${b.slug}`;
              entryMap.set(blogPath, {
                path: blogPath,
                changefreq: "monthly",
                priority: "0.8",
                lastmod
              });
            });
          } else {
            defaultEntries.forEach((entry) => {
              entryMap.set(entry.path, { ...entry, lastmod: entry.lastmod || legalDate });
            });
          }
        } catch (e) {
          defaultEntries.forEach((entry) => {
            entryMap.set(entry.path, { ...entry, lastmod: entry.lastmod || legalDate });
          });
        }

        const finalEntries = Array.from(entryMap.values());

        const urls = finalEntries.map((e) =>
          [
            `  <url>`,
            `    <loc>${base}${e.path}</loc>`,
            e.lastmod ? `    <lastmod>${e.lastmod}</lastmod>` : null,
            e.changefreq ? `    <changefreq>${e.changefreq}</changefreq>` : null,
            e.priority ? `    <priority>${e.priority}</priority>` : null,
            `  </url>`,
          ]
            .filter(Boolean)
            .join("\n"),
        );

        const xml = [
          `<?xml version="1.0" encoding="UTF-8"?>`,
          `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">`,
          ...urls,
          `</urlset>`,
        ].join("\n");

        return new Response(xml, {
          headers: {
            "Content-Type": "application/xml",
            "Cache-Control": "public, max-age=3600",
          },
        });
      },
    },
  },
});

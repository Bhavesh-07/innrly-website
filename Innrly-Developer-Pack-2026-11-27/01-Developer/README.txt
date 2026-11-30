Innrly.com Developer Pack, Nov 27, 2026 (read-only audit of the live site, checked over HTTPS)

Start with Innrly-Developer-Fix-List-2026-11-27.docx (summary + what's fixed + ticket details),
then work from Dev-Ticket-Checklist-2026-11-27.xlsx (one row per ticket: priority, page URL, issue,
exact fix, acceptance check; tick "Done?").

Copy-paste files:
- robots.txt-innrly.com.txt      -> https://innrly.com/robots.txt   (text/plain)
- llms.txt                       -> https://innrly.com/llms.txt     (text/plain, UTF-8)
- robots.txt-app.innrly.com.txt  -> https://app.innrly.com/robots.txt (text/plain) + X-Robots-Tag noindex
- schema-jsonld-corrections.html -> Organization block (fixed sameAs) + BlogPosting template
- Redirect-404-Map-2026-11-27.csv

Note: plain http:// requests from our audit machine return 500 because of our proxy, not the site.

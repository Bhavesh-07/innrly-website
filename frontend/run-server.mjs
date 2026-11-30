import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { default as appServer } from './dist/server/server.js';

const PORT = process.env.PORT || 3000;
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const CLIENT_DIR = path.join(__dirname, 'dist', 'client');

const MIME_TYPES = {
  '.html': 'text/html',
  '.css': 'text/css',
  '.js': 'application/javascript',
  '.json': 'application/json',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.txt': 'text/plain',
  '.xml': 'application/xml',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.otf': 'font/otf',
  '.eot': 'application/vnd.ms-fontobject',
  '.webmanifest': 'application/manifest+json'
};

const REDIRECTS = {
  '/features.html': '/features',
  '/services.html': '/services/accountability-pack',
  '/services': '/services/accountability-pack',
  '/pricing.html': '/pricing',
  '/contact.html': '/contact',
  '/blogs.html': '/blog',
  '/blogs': '/blog',
  '/integration.html': '/integrations',
  '/integration': '/integrations',
  '/compare/innrly-vs-inn-flow': '/integrations/inn-flow',
  '/compare/innrly-vs-inn-flow.html': '/integrations/inn-flow',
  '/compare/innrly-vs-m3': '/integrations/m3',
  '/compare/innrly-vs-m3.html': '/integrations/m3',
  '/compare/innrly-vs-quickbooks': '/integrations/quickbooks',
  '/compare/innrly-vs-quickbooks.html': '/integrations/quickbooks',
  '/compare/quickbooks': '/integrations/quickbooks',
  '/compare/quickbooks.html': '/integrations/quickbooks',
  '/solutions/labor-workforce': '/solutions/innrly-shift',
  '/solutions/labor-workforce.html': '/solutions/innrly-shift',
  '/ninety-day-free-trial.html': '/onboarding',
  '/ninety-day-free-trial': '/onboarding',
  '/privacy-policy.html': '/legal/privacy',
  '/privacy-policy': '/legal/privacy',
  '/privacy': '/legal/privacy',
  '/privacy/': '/legal/privacy',
  '/terms-of-service.html': '/legal/terms',
  '/terms-of-service': '/legal/terms',
  '/terms': '/legal/terms',
  '/terms/': '/legal/terms',
  '/login': 'https://app.innrly.com/',
  '/login/': 'https://app.innrly.com/',
  '/feed': '/rss.xml',
  '/feed/': '/rss.xml',
  '/blog/ota-reconciliation': '/blog/ota-reconciliation-guide',
  '/blog/ota-reconciliation/': '/blog/ota-reconciliation-guide',
  '/blog/Select-Service%20Hotels': '/industries/select-service',
  '/blog/Select-Service Hotels': '/industries/select-service',
  '/cookie-policy.html': '/legal/cookies',
  '/cookie-policy': '/legal/cookies',
  '/expertlink.html': '/services/accountability-pack',
  '/expertlink': '/services/accountability-pack',
  '/about.html': '/about',
};

const server = http.createServer(async (req, res) => {
  try {
    const method = req.method;
    const forwardedProto = req.headers['x-forwarded-proto'];
    const forwardedHost = req.headers['x-forwarded-host'];
    const hostHeader = req.headers.host || `localhost:${PORT}`;

    const protocol = (
      typeof forwardedProto === 'string' && forwardedProto.trim()
        ? forwardedProto.split(',')[0].trim()
        : (req.connection && req.connection.encrypted ? 'https' : 'http')
    ).toLowerCase();

    const hostNameOnly = (
      typeof forwardedHost === 'string' && forwardedHost.trim()
        ? forwardedHost.split(',')[0].trim()
        : hostHeader
    ).split(':')[0].toLowerCase();

    const effectiveHost = hostNameOnly;

    const url = new URL(req.url, `${protocol}://${effectiveHost}`);
    const pathname = url.pathname;
    console.log(`[SSR] ${method} ${pathname} (Host: ${effectiveHost}, Proto: ${protocol})`);

    // Canonical Domain & Protocol Enforcement (Audit Item 1)
    const isWww = effectiveHost === 'www.innrly.com';
    const isHttp = protocol === 'http' && (effectiveHost === 'innrly.com' || isWww);

    if (isWww || isHttp) {
      const canonicalTarget = `https://innrly.com${req.url}`;
      console.log(`[SSR] 301 Redirecting non-canonical request to: ${canonicalTarget}`);
      res.writeHead(301, {
        Location: canonicalTarget,
        'Cache-Control': 'public, max-age=31536000'
      });
      res.end();
      return;
    }

    // Only these hosts are production hosts
    const isProductionHost = effectiveHost === 'innrly.com';

    // HSTS should only be sent for HTTPS production traffic
    if (isProductionHost && protocol === 'https') {
      res.setHeader('Strict-Transport-Security', 'max-age=63072000; includeSubDomains');
    }

    // Handle /robots.txt dynamically from database
    if (pathname === '/robots.txt') {
      let fallbackRobots = '';
      try {
        const staticRobotsPath = path.join(__dirname, 'public', 'robots.txt');
        if (fs.existsSync(staticRobotsPath)) {
          fallbackRobots = fs.readFileSync(staticRobotsPath, 'utf-8');
        }
      } catch (e) {}
      if (!fallbackRobots) {
        fallbackRobots = `User-agent: *\nAllow: /\nDisallow: /control-hub\nDisallow: /control-hub/\nDisallow: /api/admin/\n\nUser-agent: GPTBot\nAllow: /\n\nSitemap: https://innrly.com/sitemap.xml\n`;
      }
      try {
        const BACKEND_URL = process.env.BACKEND_URL || 'http://127.0.0.1:8005';
        const response = await fetch(`${BACKEND_URL}/api/robots-txt`);
        if (response.ok) {
          const data = await response.json();
          res.writeHead(200, {
            'Content-Type': 'text/plain; charset=utf-8',
            'Cache-Control': 'public, max-age=3600'
          });
          res.end((data.content && data.content.trim()) ? data.content : fallbackRobots);
          return;
        }
      } catch (e) {}
      res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'public, max-age=3600' });
      res.end(fallbackRobots);
      return;
    }

    // Handle /llms.txt and /llms-full.txt dynamically from database
    if (pathname === '/llms.txt' || pathname === '/llms-full.txt') {
      const fileName = pathname === '/llms.txt' ? 'llms.txt' : 'llms-full.txt';
      let fallbackContent = '';
      try {
        const staticPath = path.join(__dirname, 'public', fileName);
        if (fs.existsSync(staticPath)) {
          fallbackContent = fs.readFileSync(staticPath, 'utf-8');
        }
      } catch (e) {}
      try {
        const BACKEND_URL = process.env.BACKEND_URL || 'http://127.0.0.1:8005';
        const response = await fetch(`${BACKEND_URL}/api/llms-txt`);
        if (response.ok) {
          const data = await response.json();
          const dbContent = pathname === '/llms.txt' ? data.llms_txt : (data.llms_full_txt || data.llms_txt);
          const content = (dbContent && dbContent.trim().length > 100) ? dbContent : fallbackContent;
          if (content) {
            res.writeHead(200, {
              'Content-Type': 'text/plain; charset=utf-8',
              'Cache-Control': 'public, max-age=3600'
            });
            res.end(content);
            return;
          }
        }
      } catch (e) {}
      if (fallbackContent) {
        res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'public, max-age=3600' });
        res.end(fallbackContent);
        return;
      }
    }

    // Handle /rss.xml
    if (pathname === '/rss.xml') {
      try {
        const BACKEND_URL = process.env.BACKEND_URL || 'http://127.0.0.1:8005';
        let posts = [];
        try {
          const response = await fetch(`${BACKEND_URL}/blog`);
          if (response.ok) {
            const data = await response.json();
            posts = (data || []).filter(p => p.status === 'published' || !p.status);
          }
        } catch (err) {}

        const rssItems = posts.slice(0, 50).map(p => {
          const pubDate = p.created_at ? new Date(p.created_at).toUTCString() : new Date().toUTCString();
          const cleanTitle = (p.title || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
          const cleanSummary = (p.summary || p.excerpt || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
          return `    <item>
      <title>${cleanTitle}</title>
      <link>https://innrly.com/blog/${p.slug}</link>
      <guid isPermaLink="true">https://innrly.com/blog/${p.slug}</guid>
      <pubDate>${pubDate}</pubDate>
      <description>${cleanSummary}</description>
    </item>`;
        }).join('\n');

        const rssXml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Innrly Blog</title>
    <link>https://innrly.com/blog</link>
    <description>Hotel back-office software, night audit automation, and financial control insights.</description>
    <language>en-us</language>
    <atom:link href="https://innrly.com/rss.xml" rel="self" type="application/rss+xml"/>
${rssItems}
  </channel>
</rss>`;

        res.writeHead(200, {
          'Content-Type': 'application/rss+xml; charset=utf-8',
          'Cache-Control': 'public, max-age=3600'
        });
        res.end(rssXml);
        return;
      } catch (err) {
        console.error('RSS error:', err);
      }
    }

    // Handle 301 Redirects for Legacy URLs
    let decodedPath = pathname;
    try { decodedPath = decodeURIComponent(pathname); } catch (e) {}
    const redirectTarget = REDIRECTS[pathname] || REDIRECTS[decodedPath];
    if (redirectTarget) {
      res.writeHead(301, { 'Location': redirectTarget, 'Content-Type': 'text/plain' });
      res.end(`Redirecting to ${redirectTarget}`);
      return;
    }

    // Proxy API requests to backend
    // Note: /integrations, /blog, /seo etc. are frontend SSR pages. Admin API requests use /api/* prefix.
    const isApiPath = pathname.startsWith('/api/') || 
                      pathname.startsWith('/admin/') ||
                      pathname === '/leads' || pathname.startsWith('/leads/') ||
                      pathname === '/users' || pathname.startsWith('/users/') ||
                      pathname === '/upload' || pathname.startsWith('/upload/') ||
                      pathname === '/uploads' || pathname.startsWith('/uploads/') ||
                      pathname === '/telemetry' || pathname.startsWith('/telemetry/');

    if (isApiPath) {
      const BACKEND_URL = process.env.BACKEND_URL || 'http://127.0.0.1:8005';
      const targetPath = pathname.startsWith('/api/') ? pathname.replace(/^\/api/, '') : pathname;
      const backendUrl = `${BACKEND_URL}${targetPath}${url.search}`;
      const backendHost = new URL(backendUrl).host;
      
      const proxyReq = http.request(backendUrl, {
        method: req.method,
        headers: {
          ...req.headers,
          host: backendHost
        },
        timeout: 10000
      }, (proxyRes) => {
        res.writeHead(proxyRes.statusCode, proxyRes.headers);
        proxyRes.pipe(res, { end: true });
      });
      
      proxyReq.on('timeout', () => {
        proxyReq.destroy();
        if (!res.headersSent) {
          res.writeHead(504, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ error: 'Backend connection timeout' }));
        }
      });
      
      if (req.method === 'GET' || req.method === 'HEAD') {
        proxyReq.end();
      } else {
        req.pipe(proxyReq, { end: true });
      }
      
      proxyReq.on('error', (err) => {
        console.error('Proxy error:', err);
        if (!res.headersSent) {
          res.writeHead(502, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ error: 'Bad Gateway - backend not responding' }));
        }
      });
      return;
    }

    // Redirect legacy /admin page visits to /control-hub
    if (pathname === '/admin' || pathname === '/admin/') {
      res.writeHead(301, { 'Location': `/control-hub${url.search}`, 'Content-Type': 'text/plain' });
      res.end('Redirecting to /control-hub');
      return;
    }

    // Check if the requested file exists in the client/ folder
    // Exclude dynamic routes from static file serving so SSR/DB handlers process them
    const isDynamicRoute = pathname === '/' ||
                           pathname === '/sitemap.xml' ||
                           pathname === '/robots.txt' ||
                           pathname === '/llms.txt' ||
                           pathname === '/llms-full.txt' ||
                           pathname === '/rss.xml';

    if (!isDynamicRoute) {
      const searchDirs = [
        CLIENT_DIR,
        path.join(__dirname, 'public'),
        path.join(__dirname, 'client'),
        path.join(__dirname, '..', 'backend', 'uploads')
      ];

      for (const dir of searchDirs) {
        const localPath = path.join(dir, pathname.replace(/^\/uploads\//, ''));
        const directPath = path.join(dir, pathname);
        const candidate = fs.existsSync(directPath) && fs.statSync(directPath).isFile() ? directPath : (fs.existsSync(localPath) && fs.statSync(localPath).isFile() ? localPath : null);

        if (candidate) {
          const ext = path.extname(candidate).toLowerCase();
          const contentType = MIME_TYPES[ext] || 'application/octet-stream';
          res.writeHead(200, { 'Content-Type': contentType, 'Cache-Control': 'public, max-age=86400' });
          fs.createReadStream(candidate).pipe(res);
          return;
        }
      }
    }

    const headers = new Headers();
    for (const [key, value] of Object.entries(req.headers)) {
      if (value === undefined) continue;
      if (Array.isArray(value)) {
        for (const v of value) {
          headers.append(key, v);
        }
      } else {
        headers.append(key, value);
      }
    }

    let body = null;
    if (method !== 'GET' && method !== 'HEAD') {
      const chunks = [];
      for await (const chunk of req) {
        chunks.push(chunk);
      }
      body = Buffer.concat(chunks);
    }

    const webRequest = new Request(url, {
      method,
      headers,
      body,
      duplex: 'half'
    });

    const webResponse = await appServer.fetch(webRequest);

    res.statusCode = webResponse.status;
    res.statusMessage = webResponse.statusText;

    const contentType = webResponse.headers.get('content-type') || '';
    const GA_ID = process.env.VITE_GA_MEASUREMENT_ID || 'G-TJZT02L07P';

    if (contentType.includes('text/html')) {
      const text = await webResponse.text();
      const secGpc = req.headers['sec-gpc'] === '1' || req.headers['dnt'] === '1';

      let modifiedText = text;
      if (secGpc && !modifiedText.includes('window.__gpcSignalDetected')) {
        modifiedText = modifiedText.replace('<head>', '<head><script>window.__gpcSignalDetected=true;</script>');
      }

      webResponse.headers.forEach((value, key) => {
        if (key.toLowerCase() !== 'content-length') {
          res.appendHeader(key, value);
        }
      });
      res.setHeader('Content-Length', Buffer.byteLength(modifiedText));
      res.end(modifiedText);
      return;
    }

    webResponse.headers.forEach((value, key) => {
      res.appendHeader(key, value);
    });

    if (webResponse.body) {
      const reader = webResponse.body.getReader();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        res.write(value);
      }
    }
    res.end();
  } catch (err) {
    console.error('Server error handling request:', err);
    res.statusCode = 500;
    res.end('Internal Server Error');
  }
});

server.listen(PORT, () => {
  console.log(`Frontend SSR server listening on http://localhost:${PORT}`);
});

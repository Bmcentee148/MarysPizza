# Launch checklist

Steps for when the production domain moves from the old WordPress site to this rebuild. These aren't defects: most can only be checked once the new site is live on the real domain. Started from the December 2026 SEO audit.

## Before the switch

- [x] **robots.txt**: done. `build.py` writes `dist/robots.txt` (allow everything, plus the `Sitemap:` line built from the homepage canonical).
- [x] **Security headers**: done. `netlify.toml` sends `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` and `Permissions-Policy` on every page (no CSP on purpose; Netlify adds HSTS itself).
- [ ] **Analytics**: none is installed. Decide whether you want it (e.g. Google Analytics or Netlify Analytics) so traffic is measured from day one.
- [ ] **Manual link check**: click the HungerRush order link and the Instagram link. They refused the audit's automated check (403 and 429), which is normal bot blocking but wasn't verified.
- [ ] **Netlify Forms**: in the Netlify dashboard, make sure form detection is turned on (Forms; newer sites start with it off) and that a form named `inquiry` shows up after a deploy. Add an email notification (Forms → Form notifications → Email) so someone at Mary's gets each message; without it, submissions only sit in the dashboard. Send one test message.
- [ ] **Ownership**: if the project is moving to the restaurant's own Netlify account, do the transfer first, so the domain, Netlify DNS and the fresh deploy below are all set up in their account (then push a small change to confirm GitHub deploys still work).
- [x] **Placeholders**: replaced. Islip Terrace's and Farmingdale's photo strips use food photos from the gallery, and Farmingdale's hero is an emblem card; swap in real store photos when they arrive.

## The switch itself (domain and DNS)

Where things stand (checked December 2026):
- `https://maryspizzaandpasta.com/` (no `www`) is the main address; `www.` and `http://` 301 to it. That matches the canonicals, sitemap, robots.txt and structured data, so keep the apex as the main address.
- The domain is registered at **GoDaddy** (expires 2027-12-09; make sure auto-renew is on). Its nameservers point to **pair.com** (`dns4.pair.com`, `ns9.ns0.com`), the old WordPress host, and we don't have access to that DNS zone.
- No `@maryspizzaandpasta.com` email is in use. The zone has only pair.com's default mail records (MX `mail1.g3.pair.com`, `mail.` and `autodiscover.` subdomains), so nothing needs carrying over. DNSSEC is off, so changing nameservers is safe.

Plan: move DNS to Netlify by changing the nameservers at GoDaddy. pair.com isn't touched.

- [ ] If the project is moving to the restaurant's Netlify account, transfer it **before** this step: the DNS zone is created in whichever team holds the project, and moving a DNS zone between teams later needs Netlify support.
- [ ] In Netlify: Domain management → add `maryspizzaandpasta.com` and make it the **primary** domain (not `www`), then choose to set up **Netlify DNS**. Netlify lists four nameservers and adds `www` as an alias that redirects to the apex.
- [ ] At GoDaddy: the domain's DNS → Nameservers → change → "I'll use my own nameservers", and enter Netlify's four exactly.
- [ ] Wait. Nameserver changes can take a few hours (up to 48) to reach everyone; meanwhile some visitors still see the old WordPress site, which is fine.
- [ ] Wait for Netlify to issue the HTTPS certificate (Domain management → HTTPS) before announcing anything.
- [ ] Keep the pair.com account until the new site is confirmed live everywhere **and** `maryspizzany.com` has moved to Netlify (see below), then it can be cancelled (no email to lose). If `@maryspizzaandpasta.com` email is ever wanted later, add its records in Netlify DNS.

## Second domain: maryspizzany.com

Also registered at GoDaddy (expires 2027-04-25; make sure auto-renew is on), but its DNS and the server doing its redirect are at **pair.com** (nameservers `dns3.pair.com`, `ns8.ns0.com`). Today only its homepage redirects; deeper addresses like `maryspizzany.com/speonk/` return a server error (500). Cancelling pair.com would break it entirely, so move it to Netlify first. `netlify.toml` already has the rules: every `maryspizzany.com` and `www.maryspizzany.com` address (http and https) 301s to the same path on `maryspizzaandpasta.com`. They do nothing until the domain points at Netlify, so they're safe to deploy first.

- [ ] Deploy the commit with the `maryspizzany.com` rules (merge to `main`).
- [ ] In Netlify: Domain management → **Add domain alias** → `maryspizzany.com`, and again for `www.maryspizzany.com`. Don't make either primary. Without the rules, Netlify would serve a full duplicate of the site on an alias.
- [ ] Set up Netlify DNS for `maryspizzany.com` (team **Domains** → the domain → its name servers; they may differ from the main domain's set).
- [ ] At GoDaddy: `maryspizzany.com` → Nameservers → "I'll use my own nameservers" → enter the four Netlify shows for this domain. DNSSEC is off, and its pair.com mail records aren't used.
- [ ] Wait for the HTTPS certificate to cover the alias (Domain management → HTTPS; use "Renew certificate" if the alias isn't listed after DNS has moved).
- [ ] Check `https://maryspizzany.com/`, `http://www.maryspizzany.com/` and `https://maryspizzany.com/speonk/` each land on the matching `maryspizzaandpasta.com` page.
- [ ] Only then cancel the pair.com account.

## Right after the switch

- [ ] Security headers arrive: load any page, check the response headers in the browser's dev tools (Network tab), and confirm the location page maps, the contact form, Order Online and the OpenTable links still work.
- [ ] HTTPS works and `http://` and `www.` redirect to `https://maryspizzaandpasta.com/`.
- [ ] Spot-check a handful of the 49 old WordPress redirects (see `redirect-plan.md`), e.g. `/home-speonk/`, `/home-islip/`, `/home-farmingdale/`.
- [ ] Submit `https://maryspizzaandpasta.com/sitemap.xml` in Google Search Console, and remove any old WordPress sitemap listed there (e.g. `/sitemap_index.xml` or `/wp-sitemap.xml`), which will now 404.
- [ ] Once the domain is the site's primary domain in Netlify, trigger a fresh deploy (Deploys → Trigger deploy), so the link preview tags (`og:url`, `og:image`) switch from the `.netlify.app` address to `https://maryspizzaandpasta.com`. The deploy log's "Link preview images served from …" line should show the real domain.
- [ ] Run the homepage and a location page through Facebook's Sharing Debugger (developers.facebook.com/tools/debug) to check the link previews and clear any old WordPress preview Facebook has cached.
- [ ] Paste the homepage and each location page into Google's Rich Results Test and confirm the brand and the three restaurants are read correctly.

## Open decision: where the Google Business Profiles link

All three Google Business Profiles currently link to the homepage, and the plan is to keep it that way at launch. The homepage structured data is built for that: it lists all three stores with full name, address, phone and hours.

The more common advice for a multi-location business is to link each profile to its own location page (`/speonk/`, `/islip-terrace/`, `/farmingdale/`): the visitor lands on that store's hours, menu and directions, and Google sees a page that matches the listing. Google doesn't publish how much this counts, so it's a convention, not a guaranteed ranking boost.

- Nothing on the site needs to change either way; the location pages already have matching structured data.
- Changing a profile's website link is a quick, reversible edit in Google Business Profile.
- Suggested timing: revisit once the new site has settled and the Farmingdale and Islip Terrace photos are in.
- [ ] Decide: keep the homepage, or switch each profile to its location page.

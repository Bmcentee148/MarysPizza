# Launch checklist

Steps for when the production domain moves from the old WordPress site to this rebuild. These aren't defects: most can only be checked once the new site is live on the real domain. Started from the December 2026 SEO audit.

## Before the switch

- [x] **robots.txt**: done. `build.py` writes `dist/robots.txt` (allow everything, plus the `Sitemap:` line built from the homepage canonical).
- [x] **Security headers**: done. `netlify.toml` sends `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` and `Permissions-Policy` on every page (no CSP on purpose; Netlify adds HSTS itself).
- [ ] **Analytics**: none is installed. Decide whether you want it (e.g. Google Analytics or Netlify Analytics) so traffic is measured from day one.
- [ ] **Manual link check**: click the HungerRush order link and the Instagram link. They refused the audit's automated check (403 and 429), which is normal bot blocking but wasn't verified.
- [ ] **Netlify Forms**: in the Netlify dashboard, make sure form detection is turned on (Forms; newer sites start with it off) and that a form named `inquiry` shows up after a deploy. Add an email notification (Forms → Form notifications → Email) so someone at Mary's gets each message; without it, submissions only sit in the dashboard. Send one test message.
- [ ] **Ownership**: if the project is moving to the restaurant's own Netlify account, do the transfer first, so the domain, DNS and the fresh deploy below are set up in their account (then push a small change to confirm GitHub deploys still work).
- [ ] **Placeholders**: launching with the "Photo coming soon" blocks on Farmingdale (5) and Islip Terrace (4) is a deliberate choice; swap in photos when they arrive.

## The switch itself (domain and DNS)

As of December 2026, `https://maryspizzaandpasta.com/` (no `www`) is the main address and `www.` and `http://` 301 to it. That matches the canonicals, sitemap, robots.txt and structured data, so keep it that way. The domain's DNS **and email** are hosted at pair.com (the old WordPress host): the MX record points to `mail1.g3.pair.com`, so there are probably `@maryspizzaandpasta.com` mailboxes there.

- [ ] In Netlify: Domain management → add `maryspizzaandpasta.com` as the **primary** domain (not `www`); Netlify adds `www.maryspizzaandpasta.com` as an alias that redirects to it.
- [ ] At pair.com (keep DNS there, so email is untouched): point the apex `A` record and the `www` record at Netlify, using the exact values Netlify's domain setup screen shows. Change only those two; leave the MX and any other mail records alone.
- [ ] A day before, if pair.com allows it, lower the TTL on those two records (e.g. to 300 seconds) so the switch, and a rollback if needed, takes effect within minutes.
- [ ] Wait for Netlify to issue the HTTPS certificate (Domain management → HTTPS) before announcing anything.
- [ ] **Don't cancel the pair.com account** until the mail setup is confirmed: cancelling hosting would likely take the email down with the old site. Send a test email to a `@maryspizzaandpasta.com` address after the switch.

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

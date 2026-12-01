# Launch checklist

Steps for when the production domain moves from the old WordPress site to this rebuild. These aren't defects: most can only be checked once the new site is live on the real domain. Started from the December 2026 SEO audit.

## Before the switch

- [x] **robots.txt**: done. `build.py` writes `dist/robots.txt` (allow everything, plus the `Sitemap:` line built from the homepage canonical).
- [x] **Security headers**: done. `netlify.toml` sends `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` and `Permissions-Policy` on every page (no CSP on purpose; Netlify adds HSTS itself).
- [ ] **Analytics**: none is installed. Decide whether you want it (e.g. Google Analytics or Netlify Analytics) so traffic is measured from day one.
- [ ] **Manual link check**: click the HungerRush order link and the Instagram link. They refused the audit's automated check (403 and 429), which is normal bot blocking but wasn't verified.

## Right after the switch

- [ ] Security headers arrive: load any page, check the response headers in the browser's dev tools (Network tab), and confirm the location page maps, the contact form, Order Online and the OpenTable links still work.
- [ ] HTTPS works and `http://` and `www.` redirect to `https://maryspizzaandpasta.com/`.
- [ ] Spot-check a handful of the 49 old WordPress redirects (see `redirect-plan.md`), e.g. `/home-speonk/`, `/home-islip/`, `/home-farmingdale/`.
- [ ] Submit `https://maryspizzaandpasta.com/sitemap.xml` in Google Search Console.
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

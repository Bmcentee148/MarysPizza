# Launch checklist

Steps for when the production domain moves from the old WordPress site to this rebuild. These aren't defects: most can only be checked once the new site is live on the real domain. Started from the December 2026 SEO audit.

## Before the switch

- [ ] **robots.txt**: add one to the build (`src/assets/` is copied to `dist/`, or write it from `build.py`) with a `Sitemap: https://maryspizzaandpasta.com/sitemap.xml` line. Without it, crawlers are allowed everywhere, which is fine, but the sitemap line helps.
- [ ] **Security headers**: `netlify.toml` has the redirects but no `[[headers]]` block. Add at least `X-Content-Type-Options: nosniff` and `Referrer-Policy: strict-origin-when-cross-origin`.
- [ ] **Analytics**: none is installed. Decide whether you want it (e.g. Google Analytics or Netlify Analytics) so traffic is measured from day one.
- [ ] **Manual link check**: click the HungerRush order link and the Instagram link. They refused the audit's automated check (403 and 429), which is normal bot blocking but wasn't verified.

## Right after the switch

- [ ] HTTPS works and `http://` and `www.` redirect to `https://maryspizzaandpasta.com/`.
- [ ] Spot-check a handful of the 49 old WordPress redirects (see `redirect-plan.md`), e.g. `/home-speonk/`, `/home-islip/`, `/home-farmingdale/`.
- [ ] Submit `https://maryspizzaandpasta.com/sitemap.xml` in Google Search Console.
- [ ] Run the homepage and a location page through Facebook's Sharing Debugger (developers.facebook.com/tools/debug) to check the link previews and clear any old WordPress preview Facebook has cached.
- [ ] Paste the homepage and each location page into Google's Rich Results Test and confirm the brand and the three restaurants are read correctly.

## Open decision: where the Google Business Profiles link

All three Google Business Profiles currently link to the homepage, and the plan is to keep it that way at launch. The homepage structured data is built for that: it lists all three stores with full name, address, phone and hours.

The more common advice for a multi-location business is to link each profile to its own location page (`/speonk/`, `/islip-terrace/`, `/farmingdale/`): the visitor lands on that store's hours, menu and directions, and Google sees a page that matches the listing. Google doesn't publish how much this counts, so it's a convention, not a guaranteed ranking boost.

- Nothing on the site needs to change either way; the location pages already have matching structured data.
- Changing a profile's website link is a quick, reversible edit in Google Business Profile.
- Suggested timing: revisit once the new site has settled and the Farmingdale and Islip Terrace photos are in.
- [ ] Decide: keep the homepage, or switch each profile to its location page.

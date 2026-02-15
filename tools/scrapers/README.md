# Data collectors

Reference collectors that turn UK lost-and-found pet posts into pipeline input
(photo + region + date).

| File | Source | Method |
|---|---|---|
| `animalsearchuk.py` | AnimalSearchUK gallery | `requests` + BeautifulSoup (static) |
| `animalsearch2.py` | AnimalSearchUK gallery | Selenium (scroll-loaded) |
| `main.py` | Facebook lost/found groups | `facebook_scraper` |
| `facebook_scrape.py` | single FB group | minimal example |

## ⚠️ Read before running

These are **references, not a licence to scrape.** Before pointing any of them at
a live site:

1. **Prefer a partnership or official API.** AnimalSearchUK, Petradar and the
   Facebook group admins share your goal (reuniting pets). A data-sharing
   agreement or the Meta Graph API is stable, consented, and doesn't break on a
   redesign. Scraping is the fallback, not the plan.
2. **Facebook scraping violates Meta's Terms of Service.** `main.py` /
   `facebook_scrape.py` are included for completeness only. Do not build a service
   on them; use the Graph API with a group admin's authorisation.
3. **Respect `robots.txt`, rate-limit, cache, and identify your crawler.** The
   scripts include polite delays — keep them.
4. **UK GDPR applies.** Posts contain personal data (names, locations, phone
   numbers, EXIF GPS). Minimise on ingest: keep the face embedding, a *town-level*
   region, and a date; reference the source post for contact rather than copying
   personal details into your database. Honour deletion requests and expire old
   records.

See [`../docs/blog/uk-deployment.md`](../docs/blog/uk-deployment.md) for the full
legal/ethical discussion.

The old committed `www.facebook.com_cookies.json` (a live session) has been
removed — never commit session cookies or credentials.

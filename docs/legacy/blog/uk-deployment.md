# Reuniting Britain's lost pets by their faces — a deployment blueprint

*How a face-recognition pipeline, a few public data feeds, and a human in the
loop could shorten the time a lost cat spends on the street — and why the hard
part isn't the model.*

---

## The problem microchips don't solve

The UK has compulsory microchipping for dogs, and from June 2024, for cats too.
It's a genuinely good policy. But it has a gap the size of a cat flap: **a chip
only helps if someone scans it.** The person who spots a nervous stray in their
garden, photographs it, and posts "anyone missing this cat? 📷 Nunthorpe area" to
a Facebook group is not carrying a microchip reader. Neither is the finder who
uploads a photo to a lost-and-found website.

So the country runs on a vast, fragmented, **image-based** reunion effort:
[AnimalSearchUK](https://www.animalsearchuk.co.uk/), Petradar, dozens of regional
"Lost & Found Pets" Facebook groups, Nextdoor posts, and the noticeboard at the
vet. Every one of these is a stream of *photos + a rough location + a date*. And
matching a "found" photo to a "lost" photo is, today, done by **humans
eyeballing** thousands of posts.

That is exactly the task a pet face-recognition system is good at — not replacing
the human judgement, but doing the eyeballing at national scale so the human only
looks at the few candidates worth looking at.

## What we actually built, and what it can do

The pipeline is deliberately boring:

```
photo → detect the face (YOLOv5-face) → align to a canonical pose
      → 512-d identity embedding (ArcFace) → cosine search in a vector DB
      → shortlist, gated by region
```

We evaluated it on **145 real held-out sightings of 13 cats** (full study in
[`EVALUATION.md`](../EVALUATION.md)). The results are good *and* honest about their
limits:

- **Precision 0.84**, rising to **0.96 once matches are gated to the sighting's
  region.**
- A single sighting matches the right enrolled pet **76%** of the time (with 5
  enrolled photos). Because lost pets are sighted repeatedly, the chance of
  catching them across **3 sightings is 99%.**
- It runs at **~1 second per image on CPU** — no GPU, so enrolling a national feed
  is cheap.

The one number that matters most for trust: at the deployed setting it wrongly
accepts a stranger's pet **~4–8%** of the time. That is why **the design assumes a
human confirms every match.** The machine narrows millions of posts to a handful;
a person makes the call.

## The architecture for a national service

```
   ┌─────────────┐   ┌─────────────┐   ┌────────────────┐
   │ Public feeds│   │ Owner uploads│  │ Finder uploads │
   │ (see below) │   │ "lost my cat"│  │ "found a cat"  │
   └──────┬──────┘   └──────┬──────┘   └───────┬────────┘
          │                 │                  │
          ▼                 ▼                  ▼
     ┌──────────────────────────────────────────────┐
     │  Ingestion: face-detect, align, embed, tag     │
     │  region + date + source + consent flag         │
     └───────────────────────┬────────────────────────┘
                             ▼
                  ┌────────────────────┐
                  │  Vector DB (Chroma/  │
                  │  Qdrant/pgvector)    │
                  │  embedding+metadata  │
                  └──────────┬───────────┘
                             ▼
          region-gated cosine search on every new item
                             ▼
                  ┌────────────────────┐
                  │  Human review queue  │  ← the crucial step
                  │  side-by-side + conf │
                  └──────────┬───────────┘
                             ▼
              confirmed match → notify both parties
```

Every ingested photo becomes a point in the vector database tagged with **region,
date, source, and a consent/licence flag.** Every *new* item (a fresh "found"
post) is searched against the standing "lost" set, region-gated, and anything
above threshold lands in a **human review queue** — two photos side by side, a
confidence score, the two locations on a map. A reviewer clicks *match* or *not*,
and only then does anyone get contacted.

## Where the data comes from — and the rules that bind it

This is the part that makes or breaks the project, and it is **legal and ethical
before it is technical.** Do not skip it.

### The honest hierarchy of data sources

1. **Partnership / official API (best).** AnimalSearchUK, Petradar and the larger
   charities have a shared interest in reunions. A data-sharing agreement or a
   read API is the *right* way in: it's stable, it's consented, and it survives a
   site redesign. **Lead with this.** A tool that demonstrably shortens reunion
   time is something these organisations want to plug into, not sue.

2. **Public feeds with terms that permit it.** Some sites publish lost/found
   galleries that are crawlable under their terms. Respect `robots.txt`, rate-limit
   hard, cache aggressively, and identify your crawler. `scrapers/animalsearchuk.py`
   in this repo is a *polite* reference (Selenium + BeautifulSoup, delays between
   requests) — but the selectors and, more importantly, the **permission** are yours
   to establish before you run it at scale.

3. **Facebook groups (fraught — treat as last resort).** This is where most of the
   real UK volume is, and it is also where the rules bite hardest:
   - Scraping Facebook **violates its Terms of Service.** The `scrapers/` folder
     includes a Facebook example for completeness, but running it against live
     groups is a ToS breach and the access route is perpetually broken by Meta on
     purpose. Don't build your service on it.
   - The sustainable route is the **Meta Graph API** with a group admin's
     authorisation, or simply **partnering with the group admins** — they are
     volunteers who would love an extra pair of (automated) eyes.

### GDPR is not optional

Pet photos come bundled with **personal data**: a poster's name, a rough home
location, sometimes a phone number, and EXIF GPS in the image. Under UK GDPR that
makes you a data controller. Concretely:

- **Lawful basis.** For owner/finder uploads to *your* service, consent is clean
  and explicit ("I want you to search for my pet"). For *scraped* third-party
  posts, "legitimate interest" is arguable but must be assessed and documented —
  and it is far weaker for contact details than for the animal photo.
- **Data minimisation.** You need the **face embedding, a coarse region, and a
  date.** You do **not** need to hoard someone's phone number or their exact
  address. Strip EXIF GPS to a town-level region on ingest. Store contact routes
  *by reference to the source post*, not copied into your DB.
- **Transparency & erasure.** Publish a privacy notice, honour deletion requests,
  and expire records (a two-year-old "found" post is noise anyway — see the time
  gate below).
- **Purpose limitation.** This data is for reuniting pets. Nothing else. No resale,
  no advertising, no "we also do people now."

A responsible deployment treats scraped data as **a lead to a public post**, not
as a private dossier to replicate. The vector DB should be able to say "this face
resembles that public post over there" without you having warehoused the poster's
personal details.

## Why the results say this is operationally ready

Being "operationally ready" doesn't mean "perfect." It means the failure modes are
understood and the design contains them. Mapping our measurements to the real
workflow:

| Concern | Measured | How the deployment handles it |
|---|---|---|
| Missing the pet | 76%/sighting, **99% over 3 sightings** | National feeds mean a lost pet is seen many times; accumulation does the work |
| Matching the wrong pet | 4% FP with region gate | **Human confirms every match** before contact |
| Look-alikes in other towns | removed | Region gate: precision 0.84 → **0.96** |
| Stale matches | — | Time gate: only compare against recent reports |
| Cost at scale | ~1 img/s on CPU | Enrol a national feed on a handful of cheap workers |
| Bad photos | 5% no face | Quality gate + warn-on-upload |

None of these needs a research breakthrough. They need engineering discipline and
a review queue.

## A staged rollout

1. **Pilot in one county** with one partner organisation and *consented* uploads
   only. Prove the reunion-time reduction on a population you have permission for.
2. **Add public feeds** you have explicit permission to index. Measure precision on
   the review queue, not in a notebook.
3. **Fine-tune the embedder** on the accumulating UK dataset (with the right
   licence — PetFace's models are research-only, so a production embedder must be
   retrained). This is the biggest quality lever after the region gate.
4. **Open an API** so the AnimalSearchUKs and Facebook group admins of the world
   can push into it — turning competitors-for-attention into a single, searchable,
   national reunion index.

## The takeaway

The model is the easy 20%. The face matcher already works well enough — **96%
precision, ~99% catch rate across a sighting campaign, on a CPU** — to be genuinely
useful *today*, as long as a human makes the final call. The hard, valuable 80% is
doing the boring things right: **consented data, GDPR-minimised storage, polite
ingestion, a human review queue, and partnerships instead of scraping.** Build
those, and you have a service that quietly reunites pets that a microchip alone
never would.

*Technical detail: [`../EVALUATION.md`](../EVALUATION.md). Deploying it:
[`../DEPLOYMENT.md`](../DEPLOYMENT.md).*

# Evaluation & operational verdict

*Reproduce with `uv run python experiments/embed_dataset.py && uv run python
experiments/evaluate.py` (and `experiments/benchmark_cpu.py` for timings). Raw
numbers land in `docs/assets/eval_summary.json`.*

## The test set

Everything below is measured on **real photos**, not synthetic data:

- **Gallery (enrolled pets):** 66 face images across **13 named cats**, stored in
  ChromaDB with a town/region tag — this is what a "missing pet" database looks
  like after owners upload photos.
- **Query set (sightings):** **145 held-out photos** from a *different* photo
  session — 119 of pets that are in the gallery ("genuine") and 26 of pets that
  are **not** ("impostor": `callie`, plus 22 `unknown` cats). Nothing in the query
  set was used to enrol.
- **Failure at the door:** 8 of 153 candidate images (5%) had **no detectable
  face** and never reached the matcher. That is a real, non-zero funnel loss.

This genuine/impostor split is the important part: it lets us measure **false
positives**, which is what the user cares about most.

## 1. Do genuine and impostor pets actually separate?

![Score distributions](assets/score_dist.png)

| | median cosine distance |
|---|---|
| Genuine (same pet, best gallery image) | **0.18** |
| Impostor (different pet, best gallery image) | **0.30** |

They separate — but they **overlap**. A well-lit, frontal photo of a different
tabby can land closer than a motion-blurred photo of the right cat. There is no
threshold that cleanly divides them, which is why this is a *shortlisting* tool,
not an oracle.

## 2. Where to set the threshold

![Threshold sweep](assets/threshold_sweep.png)

At the deployed threshold **0.27** (cosine distance):

| Metric | Value |
|---|---|
| Precision | 0.84 |
| Recall (per single sighting) | 0.71 |
| F1 | 0.77 |
| Impostor false-accept rate | **7.7%** |

The F1-optimal threshold is slightly higher (0.31, F1 0.79) but accepts more
impostors. **0.27 is a defensible, slightly precision-leaning choice.** Lower it
and recall collapses; raise it and false positives climb.

## 3. How many photos do you need to enrol a pet?

This is the headline question. We vary the number of enrolled photos per pet and
measure the match rate on held-out sightings:

![Enrolled photos needed](assets/gallery_size.png)

| Enrolled photos | Per-sighting match rate |
|---|---|
| 1 | 36% |
| 2 | 53% |
| 3 | 63% |
| 4 | 72% |
| **5** | **76%** ← plateau |
| 6 | 74% (noise; fewer pets have 6) |

**5 photos is the sweet spot.** Beyond that, adding photos of the *same* poses
gives diminishing returns — variety (different angles, lighting) matters more
than count.

### "Guaranteed" match from future sightings

No single photo *guarantees* a match — 76% per sighting is the ceiling. But a lost
cat is rarely seen exactly once. It is tempting to treat sightings as
*independent* draws at the 76% rate — `1 - (1-p)^n` — which predicts 94% at two
sightings and 99% at three. But a given cat's photos are **not** independent:
same animal, same awkward angles, same coat defeating the same detail, so they
fail together. Measuring it directly instead (`experiments/multi_sighting.py`:
for each pet, sample n of its *actual* sightings, catch = any one matches) gives
the honest curve, which sits just below the independence line:

| Sightings of the same cat | Independence `1−(1−p)ⁿ` | **Measured** |
|---|---|---|
| 1 | 71% | **68%** |
| 2 | 92% | **88%** |
| 3 | 98% | **96%** |
| 4 | 99% | **99%** |

(See `docs/assets/multi_sighting.png`. The per-sighting base rate here is the
full-gallery 0.71, slightly below the 0.76 five-photo figure; the independence
column uses that same 0.71 so the comparison isolates the correlation penalty,
which is a real but modest ~2–4 points.)

So the practical answer to *"how many cat pictures to save so future sightings
match?"* is: **enrol ~5 good, varied photos**, and rely on the fact that a
genuinely lost pet generates multiple sightings. The compounding is real — three
real sightings clear 95% — just a little weaker than independence flatters it to
be. Caveat: some held-out photos may be near-duplicates from one session, which
would make the measured curve, if anything, slightly optimistic.

> ⚠️ The original repo's `num_images_acc.png` suggested ~100% at 4–5 images. That
> measurement reused the same small set and let the evaluator cherry-pick the best
> of several *query* images, so it was optimistic. The 76% plateau here is the
> honest held-out number.

## 4. Reducing false positives with geolocation

Every real sighting has a location. Restricting candidate matches to the **same
region** as the sighting is the single biggest quality lever measured:

| | True positives | False positives | Precision |
|---|---|---|---|
| No gate | 85 | 16 | 0.84 |
| **Region gate** | **91** | **4** | **0.96** |

False positives dropped **75%** *and* true positives went **up** — because
same-region filtering removes distant look-alike cats that were previously
out-ranking the correct pet.

**"Region" is really a radius.** This experiment gated on town-name equality, but
in the test set the nearest two *distinct* pets live 26 km apart (Runcorn and
Altrincham), so almost any sane radius separates them — the measured gain
reflects removing look-alikes tens to hundreds of km away. The deployed matcher
therefore implements a **continuous, expanding-radius gate** rather than string
matching: `Pipeline.match(embedding, lat=…, lon=…, sighting_time=…)` keeps a
candidate only if it lies within `R = min(max, base + growth × days_missing)` km
of the sighting, so the net widens the longer a pet has been missing. A
`max_report_age_days` recency cutoff drops stale reports. The legacy
`region="town"` path remains for coarse gating.

Two caveats. First, the radius that actually matters — how far a lost cat roams —
can't be read off this dataset (the test cats never went missing); the defaults
(~2 km base, growing ~1.5 km/day) lean on cat-behaviour priors and should be
tuned in deployment. Second, geolocation disambiguates *between* areas, never
*within* one: Runcorn alone holds 5 different cats in this set, where geography is
useless and only the embedding — and ultimately a human — can tell them apart.

## 5. Per-identity reality check

Recall at 0.27 varies enormously by individual:

| Pet | Recall | | Pet | Recall |
|---|---|---|---|---|
| crystal | 5/5 (100%) | | lola | 4/6 (67%) |
| mia | 1/1 (100%) | | morgana | 5/8 (62%) |
| ginge | 25/29 (86%) | | lightning | 2/4 (50%) |
| mabel | 5/6 (83%) | | clara | 3/7 (43%) |
| charles | 26/32 (81%) | | coco | 6/14 (43%) |
| | | | thunder | 3/7 (43%) |

The low performers (`clara`, `coco`, `thunder`) are dominated by hard photos —
profile angles, distance, dark fur losing detail. This variance is why a
per-match **confidence score** shown to a human is essential; aggregate numbers
hide that some pets are much harder than others.

## 6. Can it run on CPU? Yes.

Measured on a 12-core desktop CPU, torch 2.13 CPU build, 25-image sample:

| Stage | Warm latency (median) |
|---|---|
| Detect (YOLOv5-face @ 800px) | 1.03 s |
| Align | 0.04 s |
| Embed (ArcFace r50) | 0.08 s |
| Vector search (ChromaDB) | 0.002 s |
| **End-to-end per image** | **~1.1 s** |

Model load is a one-time **1.3 s + 0.35 s** — so a service must cache models in
memory (the original scripts reloaded them every call, wasting ~0.9 s/embedding;
`findmypet.Pipeline` fixes this). **Detection dominates cost.** GPU is a
nice-to-have for throughput, not a requirement. For a national dataset the
bottleneck is enrolment throughput, which is trivially parallel across CPU
workers.

## 7. Model-improvement roadmap

Ranked by expected payoff for *this* use case:

1. **Region + time gating (done for region).** Also gate on report recency — a cat
   lost yesterday shouldn't match a found-report from two years ago.
2. **Multi-image enrolment templates.** Store a *centroid* (or medoid) embedding
   per pet instead of N independent points, and require agreement across enrolled
   views. Cuts the same-region look-alike confusion.
3. **Quality gating at upload.** 5% of images have no face; more have faces too
   small/blurred to embed well. Reject or warn on low detector confidence and
   small face-box area *before* enrolment.
4. **Fine-tune the embedder on UK pets.** PetFace is trained on a research dataset
   (and is non-commercial). A domain-specific fine-tune on scraped UK lost/found
   photos would likely tighten the genuine/impostor gap — the biggest structural
   win, at real cost.
5. **Fuse a coat-colour / breed classifier.** A cheap secondary signal (ginger vs
   tabby vs black) as an additional `where` filter removes obvious non-matches the
   face embedding sometimes ranks highly.
6. **Test-time augmentation / larger detector input** for hard poses, traded
   against the CPU latency budget.

## Verdict

**The system works as an assistive shortlister, and the evidence supports
deploying it that way — not as an unattended auto-reuniter.**

- With 5 enrolled photos, region gating, and multi-sighting accumulation, the
  probability of surfacing the correct pet across a lost-pet campaign is **>95%**,
  at **96% precision**.
- It runs on commodity CPU at ~1 image/second — cheap enough to enrol a national
  feed of scraped lost/found posts.
- It will still produce wrong matches ~4% of the time and miss hard single photos,
  so **a human must confirm every match before an owner is contacted.** Present
  the candidate, the confidence, and both photos side by side, and let a person
  say yes. Used that way, it is genuinely operationally ready.

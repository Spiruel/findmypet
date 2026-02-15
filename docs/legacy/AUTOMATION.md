# Can this be 100% automatic and reliable? What would it take?

Short answer: **you can automate the large easy majority and make it very
reliable, but "100% automatic *and* reliable" is the wrong target** — and chasing
it is how you ship a system that hands someone the wrong cat. The right target is
**high-confidence auto-confirm + calibrated abstention**, where the machine
resolves the clear cases itself and escalates only the genuinely ambiguous ones.

Here is the honest map from where we are (~96% precision, human-in-the-loop) to
"mostly automatic, highly reliable", and where the real ML breakthroughs are.

## Why not literally 100%?

Two hard walls:

1. **Information limit.** Two unmarked tabbies, or two black cats, photographed in
   poor light, can be genuinely indistinguishable — even to an expert, even in
   principle, from the pixels available. No model beats missing information.
2. **Asymmetric cost.** A false reunion (contacting the wrong owner, or worse) is
   far more damaging than a missed match. So the operating point should be
   *precision-obsessed*, which means **abstaining** when unsure, not guessing. A
   system that abstains isn't 100% automatic — and that's correct behaviour.

So reframe the goal: **maximise the fraction of cases auto-resolved at a precision
you'd stake a reunion on** (say ≥99.5%), and route the rest to a human. That
fraction is what to push toward 100%.

## The single biggest lever: nose-print (snout) biometrics

A cat/dog **nose print** — the ridge-and-bead pattern on the rhinarium — is
believed to be **individually unique, like a human fingerprint.** It is the
closest thing to a hard biometric pets have, and it is the real "SOTA breakthrough"
you're asking about:

- **Commercial state of the art:** [Petnow](https://petnow.io/) does nose-print
  recognition for dogs (and face for cats) from a phone camera and reports
  fingerprint-grade verification accuracy. Other players: iANIMAL/NOSEiD, MUX,
  various shelter-intake systems. Academic dog/cat nose-print re-ID papers exist
  and report very high 1:1 verification rates.
- **Why it's powerful:** it turns 1:N *identification* (hard) into 1:1
  *verification* (much easier and far more reliable). Once face-ID has shortlisted
  a candidate, a nose-print check can **auto-confirm** at biometric precision.
- **The catch — capture quality.** A nose print needs a **close-up, in-focus,
  well-lit** shot of the nose. You get that at **enrolment** (owner cooperates) and
  **shelter intake** (animal in hand). You almost never get it from a doorbell cam
  of a fleeing stray. So nose-print doesn't replace face-ID in the opportunistic
  sighting funnel — it **corroborates** it at the confirmation step.

**Design implication:** two-stage biometrics.
- **Stage 1 (recall):** face embedding on the messy sighting photo → shortlist.
  Works at distance, handles bad angles. This is what this repo does today.
- **Stage 2 (precision):** if a nose-print exists for the shortlisted pet and the
  sighting/finder can supply a close-up, run a 1:1 nose-print verification →
  auto-confirm. If not, escalate to a human.

That two-stage design is the concrete path to auto-resolving most cases reliably.

## Other orthogonal signals to fuse

Reliability compounds when you fuse **independent** signals, each of which the
others are blind to:

1. **Coat-pattern / colour matching.** For patterned cats (tabby swirls, calico
   patches, tuxedo masks) the coat is nearly as individuating as a face and is
   visible in exactly the distant photos where the face embedding struggles. A
   dedicated pattern-matcher (or a segmentation + descriptor) is a strong,
   cheap-to-add second modality. Weaker for solid-colour animals and most dogs.
2. **Breed / species / size / sex classifiers** as metadata gates. A ginger DSH
   shouldn't shortlist against a grey Persian. These are `where`-filters that cost
   nothing and remove whole error classes.
3. **Region + time gating** (region already implemented: precision 0.84→0.96). Add
   recency — don't match a cat lost yesterday against a two-year-old found report.
4. **Microchip corroboration.** If either party *did* get a scan, that's ground
   truth — fuse it in as a hard confirm/deny.

Fusing calibrated scores from these independent modalities (e.g. a small learned
combiner, or a product-of-experts) is what pushes the auto-confirm precision to the
≥99.5% needed to remove the human for the easy cases.

## ML breakthroughs worth tracking (and using)

- **Self-supervised foundation embeddings** (DINOv2-class) fine-tuned on animal
  re-ID. These give much stronger, more pose-robust features than a from-scratch
  ArcFace r50, and transfer well with limited labels — likely the biggest *face*
  quality jump available. PetFace (ECCV 2024) itself is a step here; a DINOv2
  fine-tune on UK pets would plausibly close much of the genuine/impostor overlap.
- **Metric-learning + hard-negative mining on domain data.** The overlap in our
  score distributions is dominated by same-breed look-alikes; training explicitly
  against hard negatives (same breed, same colour) tightens exactly that gap.
- **Quality-aware embeddings / abstention heads.** Models that output a
  *calibrated* uncertainty (not just a distance) so the system knows when to
  auto-confirm vs escalate. This is the piece that makes "automatic" safe.
- **Test-time augmentation & multi-view templates.** Store a per-pet template from
  several enrolled views and require agreement — cuts single-photo flukes.
- **Animal pose/landmark models beyond 5 points** (dense keypoints, e.g.
  animal-pose transformers) for better alignment of hard profiles, which is where
  recall currently bleeds.

## Train on all of PetFace — don't just download it

Today the system uses two **frozen** per-species checkpoints (`cat.pt`, `dog.pt`)
that were trained on the PetFace dataset. But that dataset is far larger than the
two files we borrow: **250,000+ identities across 13 animal families**, many photos
per individual. Using the dataset itself is where the largest embedder headroom is.

**Today** | **New approach**
---|---
Two frozen per-species ArcFace-r50 checkpoints, margin-softmax, trained from scratch | **Self-supervised pretraining** (DINOv2/iBOT-class) on *all 13 families'* images — no labels — for a robust "animal-face" backbone
One embedding per photo; enrolment photos averaged at query time | **Metric fine-tune** on cats+dogs with sub-centre ArcFace + **online hard-negative mining** (same breed, same colour)
— | **Set-based template head**: learn to aggregate a pet's several enrolment photos into *one* template (trains the "5 photos" step directly)
— | **Diffusion augmentation** (the PetFace repo ships `diffusers`) to synthesise pose/lighting variants for thin-tail IDs

Each piece targets a weakness we **measured**:

- SSL backbone → the 5% no-face photos and hard-pose recall bleed.
- Hard-negative mining → the genuine/impostor **overlap** (medians 0.18 vs 0.30)
  that caps recall and drives the 43–100% per-pet spread.
- Set-based head → a better enrolment template than averaging five embeddings.

### Projected gains (illustrative, **not** measured)

If a stronger embedder pulled the genuine/impostor medians apart from **0.18 / 0.30**
toward, say, **0.13 / 0.37**, the overlap shrinks and plausibly:

- Per-sighting recall rises from **76%** toward the **mid-80s%** → 2-sighting
  cumulative catch from 94% to roughly **98%**.
- The **per-identity recall floor** lifts (today 43% for hard pets like `coco`,
  `thunder`) so one threshold works evenly across pets — the real prize.
- A **unified multi-species backbone** (rabbits, horses, …) comes essentially free.

These are mechanism-based projections to size the opportunity. The honest test is
to run the training and re-measure with `experiments/evaluate.py`.

**Caveats.** *Licence:* PetFace dataset and models are **non-commercial research
only** and access-gated — fine for R&D, but a commercial deployment must retrain on
licensed data. *Compute:* SSL pretraining across millions of images is GPU-days.

## What "as automatic as responsibly possible" looks like

```
sighting photo
   │
   ▼  face-ID (recall)                     ── works on distant/bad photos
shortlist, region+time+breed gated
   │
   ├─ rare pattern / very high face score + coat match ─► AUTO-CONFIRM (≥99.5% P)
   │
   ├─ nose-print available on both sides ─► 1:1 verify ─► AUTO-CONFIRM
   │
   └─ ambiguous (look-alike, low quality) ─► HUMAN REVIEW  (small % of volume)
                                                   │
                                                   ▼ feeds labels back to fine-tune
```

- **Auto-confirm** the cases where an *independent second modality agrees* or the
  pet is genuinely distinctive. This is a large fraction of real cases and can be
  safe at biometric precision.
- **Abstain and escalate** the look-alikes. The human reviewer's decisions become
  training labels — the system gets more automatic over time without ever lowering
  the precision bar.

## Bottom line

- **Snout/nose-print is the real breakthrough** and the key to reliable
  auto-confirmation — but it's a **verification** tool that needs a good close-up,
  so it complements rather than replaces the face-ID recall stage.
- **Full, unconditional automation is not a responsible goal**; **conditional
  automation with abstention is**, and it's achievable: fuse face + nose-print +
  coat + metadata, calibrate confidence, auto-resolve the clear majority, escalate
  the rest, and learn from the escalations.
- Concretely, the highest-ROI additions on top of this repo, in order:
  **(1) region+time gating** (region done), **(2) a nose-print verification stage**,
  **(3) coat-pattern fusion**, **(4) a DINOv2-class embedder fine-tuned on UK pets
  with calibrated abstention.**

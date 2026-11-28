# eval_v3 exam B (addendum): the frozen route rule on purchases by exam buyers

Written and committed **before exam B is run**, after exam A (`RESULTS.md`) showed that only 1 of 25 exam buildings has a findable
route. The rules are **not changed**: exam B runs the code frozen at `668550b` (`eval_v3-frozen`). Exam A's results stand as
reported; exam B is reported next to them, never instead of them.

## Why
Exam A asked "how will this building's furniture be bought?" and the answer was invisible for 24 of 25 exam buildings. Exam B asks
the same question from the other end, like the route test did: start from a furniture purchase that **is** published, and ask
whether the frozen rule, run a year before it, names the route it went through. The truth is read from the notice itself, by the
frozen labeller, so nothing depends on finding a decision or a news item.

## Units (`eval_v3/exam_b.py` builds them; nothing is chosen by hand)
- Every Hilma **ContractAwardNotice** published **2023-01-01 .. 2026-11-28** with a CPV 39* code that passes the frozen furniture
  filter (`pipeline.product_match`, industry furniture), not cancelled.
- The buyer (`organisationNationalRegistrationNumber`) is an **exam buyer**: `split.buyer_split(id) == "test"` (sha1 mod 3 = 0 and
  not one of the 76 forced-train buyers). Central purchasing bodies are excluded (the route test's `CENTRAL` names: Hansel,
  KL-Kuntahankinnat, Sarastia, Tuomi Logistiikka, Monetra, Sansia, hankintakeskus, hankintapalvelu).
- **Excluded:** awards that set up the buyer's own framework or DPS (`label_purchase(...)["own_framework_setup"]`): they're the
  framework itself, not a purchase through a route. Counted and reported.
- One unit per procedure (first award notice of the procedure).

## Truth, prediction, metrics
- **Truth:** `pipeline.label_purchase(n, as_of=None)["label"]` (frozen labeller: linked-parent resolution, Hansel DPS family,
  framework call-off words).
- **Prediction:** `rules.predict_v3(unit, as_of = publication − 365 days, exclude_procedure = the notice's procedure,
  exclude_notices = [the notice])` with `unit = {owner_ids: [buyer], name: notice title, building_type: ""}` (no construction
  notices, so the inside/lease rules can't fire). v2 = `predict_v3(...)["v2_route"]`; baseline always-OPEN.
- **Metrics:** per predicted class precision with Wilson 95% intervals; accuracy over all units (UNKNOWN prediction = wrong);
  commitment (share not UNKNOWN); the same pass criterion as PROTOCOL (1): v3 precision ≥ 0.6 on DPS and on framework call-offs,
  each if ≥ 5 predictions.
- **Known bias, stated now:** only published purchases are units, so framework call-offs (mostly unpublished) are under-counted and
  OPEN and DPS call-offs over-counted, exactly as in the route test. Always-OPEN benefits from this.

## One run
`python -m eval_v3.exam_b --frozen 668550b` refuses to run if the rule files differ from the frozen commit or if its output exists.
Output: `eval_v3/exam_b/results.json` and `eval_v3/exam_b/RESULTS_B.md`.

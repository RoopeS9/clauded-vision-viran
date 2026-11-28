# Handoff: Win before the tender drops (Viran challenge)

State on 28 Nov 2026, Prompt Strategy Hackathon (`hackathon-05`). Submission is **strict: Sun 29 Nov, 15:00 Helsinki**, then a 5–10 min demo with Viran's judges.

## What we're building, in one line

**Foresee → Collect → Match → Qualify.** Viran reads every public tender the day it's published; by then the spec is written. We add the step before Collect: read the public traces a project leaves (council decisions, contractor news, construction notices), predict which tender is coming, for which supplier type and when, check every claim word for word against its source, and turn green when it's time to act.

Viran judges on: **creativity, proof on real dated cases, interpretability (no black box)**. They explicitly don't judge dashboards.

## Links (claude.ai artifacts, private to the owner unless shared)

| What | Link |
|---|---|
| Pitch map (whiteboard, shared with the team; the source of truth for the pitch) | https://claude.ai/artifact/2PrGCHZp9vpenJZLgR1CGF |
| Pipeline demo (framework tree, 3 cases, traffic light) | https://claude.ai/artifact/9q1cr7sbqPVPL6SLbZNERx (source: `demos/pipeline-demo.html`) |
| Dataset field guide (ELI5 + charts) | https://claude.ai/artifact/DEmtSq1gh8kG1xcEwwYmzv (source: `demos/field-guide.html`) |

## Decisions made

- **Pitch (5–10 min):** 1 Ongelma (20–30 s) → 2 Keitä olemme (10 s) → 3 Mitä rakensimme, live replay of Noodi (2–3 min) → 4 Todisteet ja skaalautuminen (held-out score, onboarding a new industry) → 5 Predict the next tender live, plus the impact line.
- **Framing:** the problem is not a short bid window. It's that *by publication the spec is already written*. One lead case: **Noodi**. Our own numbers only. Materials in English.
- **The five-sentence pitch** is on the pitch map (editable).
- **Demonstrator:** a Claude artifact for the story and proof, plus a **simple deployed web page** for live predictions. It runs on our server behind a password (judges get access), moving to Maritime if there's time.
- **Teaser:** under 60 s. A 3D building rises, signals fire, branches go to suppliers, the light turns green. Style: white scene, dark lines, one blue accent.

## Build list (priority order; also on the pitch map)

1. Live page backend: wrap the pipeline, stream each step (FastAPI)
2. Live page front: one input, step stream, result card
3. Deploy behind a password; cache 2–3 backup runs
4. **Held-out test**: frozen rules on unseen post-cutoff cases → a score (the Proof slide)
5. Fix buyer matching (see Known issues), recompute 52% / 22 mo
6. Noodi as a verified case file + artifact proof/rules views
7. Money line: Noodi ≥ €0.98M of follow-on tenders; € a year of fit-out tenders
8. Teaser video
9. Hub write-up + this repo's README polished

## Verified numbers (with sources)

| Claim | Number | Source |
|---|---|---|
| Single-bid share | 36% of awarded lots with a bid count (n=14,418) | Viran dataset `notices.parquet` |
| Bid window | median 30 days call → deadline | Viran dataset |
| Call → award | median 95 days (107 for open calls Dec 2025–Mar 2026) | Viran dataset |
| Fit-out follows construction | 45/86 furniture-relevant buildings (52%) within 36 mo, median 22 mo (IQR 13–29) | Viran dataset, matcher_v2 (`analysis/q16.py`); a floor, being recomputed |
| Noodi completion stated | "Research Hub valmistuu kesällä 2026", 7.5.2024 | SRV release; quote verified (`cases/evidence/ev_noo_srv_2024.json`) |
| Noodi lab-furniture call | published 21.12.2025, bids due 2.2.2026 (42 days), 4 lots with 5/3/2/3 bids, €286,800 | Hilma notices 37017 (call) and 61695 (award) |
| Noodi lab equipment | 10 tenders Mar–Oct 2026, 8 inside the window, 2 just after handover | Hilma / Viran dataset |
| Noodi follow-on value | ≥ €0.98M (lab furniture 286,600 + cold storage 351,000 + biosafety 212,000 + incubators 130,000; 4 of 12 notices state a value) | Hilma |
| Ikaalinen | completion stated 16.6.2025 → furniture call 13.3.2026, inside the window, 270 days | `cases/ikaalinen_school.json` (passes verifier incl. dataset cross-check) |
| Neumarkt (DE) | city news 22.9.2023 "Herbst 2026" → furniture calls 13.11.2026, 1,148 days | `schema/examples/neumarkt_fire_station.json` |
| Finland public procurement | ~€45B a year | publicprocurement.fi (Public Procurement Advisory Unit) |
| EU public procurement | ~€2.6T a year; a 1% efficiency gain ≈ €20B a year | European Commission, single-market-economy.ec.europa.eu |
| Less competition in EU procurement | fewer bids in the 10 years to 2021 | European Court of Auditors, Special report 28/2023 |

Live predictions: **Mankala school, Järvenpää** (renovation, in use from 1/2028) → furniture tender Apr 2027 – Jan 2028, green since 30.10.2026; buying route UNCLEAR (no own framework; Hansel/Tuomi DPSs exist). **Kauramäki, Jyväskylä** (new build, opens Aug 2028) → yellow; Jyväskylä buys daycare furniture through its own DPS, so join it.

## Repo map

| Path | What |
|---|---|
| `extract_evidence.py` | Fetch page/PDF → text snapshot → Claude Opus 5.5 extracts an Evidence record (verbatim quotes only) |
| `buying_route.py` | Hilma eForms API: own frameworks/DPS, joint ones, plans, past calls, central routes → OPEN / DPS / FRAMEWORK / UNCLEAR |
| `verify.py` + `VERIFY.md` | 17 checks: schema, references, no future evidence, frozen windows, honest outcomes, quotes in source (C16), money in quote (C17), triage rule, dataset cross-check, industry playbooks |
| `onboard_industry.py` | Few-shot (furniture + lab) → draft playbook for a new industry, always `draft` + hypothesis clocks |
| `schema/` | Case-file schema, signal registry (`signal_types.yaml`), industry schema, supplier profiles, worked examples |
| `industries/` | Playbooks: furniture, lab_equipment (reviewed); modular_buildings, av_it_integration (drafts); `positions.yaml` |
| `cases/` | Ikaalinen case file, extracted evidence, buying-route results, page snapshots (`sources/`, needed for C16) |
| `tests/` | 41 tests, one broken rule each |
| `analysis/` | The DuckDB scripts behind our numbers (run from the dataset folder; see below) |
| `demos/` | HTML sources of the two artifacts |

## Running it

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q tests            # 41 tests
python verify.py --dataset <path>/win-before-the-tender-drops/data/notices.parquet
python buying_route.py --buyer "Järvenpään kaupunki"
python extract_evidence.py <url> --project "<name>" --buyer "<buyer>" --id ev_xxx --out cases/evidence/ev_xxx.json
```

Secrets go in `.env` (git-ignored) or the environment: `ANTHROPIC_API_KEY`, `HILMA_API_KEY` (Hilma avp-read subscription key, free self-service at hns-hilma-prod-apim.developer.azure-api.net).

Dataset: `viran-ai/win-before-the-tender-drops` on Hugging Face (gated; accept terms, then `hf download ... --repo-type dataset`). Not in this repo (300 MB). Analysis scripts expect to run with the dataset folder as the working directory (`data/notices.parquet`).

Hilma API endpoints that work:
- Search (live, eForms): `POST https://api.hankintailmoitukset.fi/avp/eformnotices/docs/search`. Filter on `organisationNationalRegistrationNumber`; `organisationNameFi` is searchable but not filterable.
- Full notice: `GET https://api.hankintailmoitukset.fi/avp-eforms/external-read/v1/notice/{noticeId}` returns a base64 eForms XML. Bid counts are in `efac:ReceivedSubmissionsStatistics`.
- The old index `avp/notices/docs/search` stops at Aug 2023. Don't use it.

## Known issues

- **Matcher bug:** `analysis/q14.py` `bkey()` matches buyers by their first 3 name words. It merged three Spanish universities ("rectorado de la universidad…"). Fix: match on business ID, then the full normalised name. The 52% / 22 mo figures may shift slightly.
- **ST02 window (0–9 months before completion) is a hypothesis**, set on worked examples. The verifier refuses to score it in a `test` case until it is calibrated.
- **All current cases are `worked_example`s**: studied by hand, never scored. The held-out test (build #4) is the real proof.
- **Page-metadata dates don't count as proof** (C07). Prefer in-document dates or Wayback snapshots.
- Hilma notice web pages are rendered by JavaScript, so fetch through the API, not the HTML.
- **Office-furniture framework periods** in `buying_route.py` are assumed to be 4 years when a title has no years.
- **Draft playbooks need review:** modular_buildings borrowed ST07 for "temporary premises needed" (needs its own signal type). av_it_integration assumed AV/IT work sits in the builder's contract, but at Noodi it was tendered separately.
- Local shell gotcha: a stale `ANTHROPIC_API_KEY` inherited by the terminal gave 401s; the working key was in `~/.zshrc`.

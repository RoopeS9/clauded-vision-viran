# ST01 recomputed with fixed buyer matching

Script: `analysis/st01_recompute.py` (uses `analysis/st01_lib.py`; buyer fix is in `analysis/q14.py`). Data: `notices.parquet`, last notice 2026-11-26. Output: `st01_recomputed.json`, `st01_spotcheck_sample.txt`.

## New buyer rule
Two buyers are the same if they share a normalised business ID (country prefix, spaces, dashes, dots stripped; IDs under 5 characters, without a digit, or placeholders such as `ORG-0001`, `COM`, `PUBL`, `EP` are ignored) **or** the same full normalised name (accents, punctuation stripped). Union-find over both, built from every notice. The title rule is unchanged (matcher_v2).

## Old vs new (furniture-relevant whole-building tenders started by 2024; fit-out within 36 months)

| | Old (first 3 name words) | New (ID or full name) |
|---|---|---|
| Buildings (n) | 86 | 86 |
| Followed by fit-out | 45 (52.3%) | **50 (58.1%)** |
| Median first fit-out lag | 22.1 mo (673 d) | **22.0 mo (669 d)** |
| IQR | 13.5 - 28.6 mo | **12.7 - 28.5 mo** |
| New build | 15/23 (65%), median 27.4 mo | 17/23 (74%), 24.6 mo |
| Extension | 17/26 (65%), 20.9 mo | 19/26 (73%), 20.9 mo |
| Renovation | 13/37 (35%), 22.1 mo | 14/37 (38%), 23.5 mo |
| First fit-out division | 39: 37, 33: 4, 44: 4, 30: 2, 37: 1, 38: 1 | 39: 42, 33: 5, 44: 4, 32: 2, 30: 2 |

The old figures reproduce exactly (45/86, 22 mo, IQR 13-29). The headline barely moves: **median 22 months stays, the rate rises from 52% to 58%**. The old rule lost nothing real and gained a false match; the new rule removes it and adds six true ones.
- One old match was false: a new-build classroom block at Universidad Miguel Hernández de Elche was matched to equipment calls for Universitat de València ("campus de tarongers"). The three-word key `rectorado de la` merged Valencia, Granada, Elche, Sevilla and Zaragoza.
- Six matches are new, because the same buyer appeared under different name spellings or sub-units with a shared business ID: Bergen kommune (Tunesflaten, Holen skole), Kouvola (Sarkola school), Södra Ålands utbildningsdistrikt (Kyrkby), Sociedad de Infraestructuras (Alcalá de Guadaíra prison). All six read as true by eye.

## Spot check: 20 random matches (new rule, seed 20261128)
Verdict is by eye on the two titles (same buyer and the same named project?). Full sample text: `st01_spotcheck_sample.txt`.

| # | Country | Construction notice -> fit-out | Verdict |
|---|---|---|---|
| 1 | ES | Rehabilitation of Alcalá de Guadaíra prison -> equipment for the same prison | correct |
| 2 | FI | Pjelax school and daycare, building works -> kitchen equipment for it | correct |
| 3 | FR | Restructuring of the Paul Vaillant-Couturier school group (Clichy) -> furniture for it | correct |
| 4 | FI | Extension of Kyrkby upper-comprehensive school -> inventory for it | correct |
| 5 | IT | Biobank refurbishment at the Ospedale di Circolo, Varese -> operating bed for the Ospedale Filippo del Ponte, Varese | **wrong** (same health trust, different hospital) |
| 6 | PT | Fernando Lopes Graça school upgrade and extension -> equipment for it | correct |
| 7 | NO | New Husabø lower-secondary school -> loose furniture for it | correct |
| 8 | NO | New Kvaløysletta school (Tromsø) -> furniture for it | correct |
| 9 | NO | New Wilds minne school with sports hall -> furniture for Wilds minne and Vågsbygd | correct |
| 10 | PT | Same Cascais school, second construction notice -> same equipment call | correct, but a duplicate of #6 |
| 11 | IT | New Rodari primary school (Saronno) -> school furniture for it | correct |
| 12 | NO | Tunesflaten modular school (Bergen) -> DPS furniture call for it | correct |
| 13 | NO | New Kirkenes kindergarten -> furniture for it | correct |
| 14 | FR | Extension of the Lhermitte and David schools -> kitchen equipment for them | correct |
| 15 | PT | Avanca school centre upgrade -> IT and telephone equipment for it | correct (project right; IT, not furniture) |
| 16 | FI | New Sarkola school (Kouvola) -> loose furniture and furniture design | correct |
| 17 | PT | Part of the Pulido Valente hospital wing -> hospital equipment for the continuing-care units there | correct |
| 18 | NO | Deichman library, Grünerløkka branch, interior contract -> signage for the new Deichman main library | **wrong** (different library) |
| 19 | FR | Rosa Parks / Anatole France schools (Pré-Saint-Gervais) -> school furniture for them | correct |
| 20 | PT | Ílhavo school upgrade -> kitchen equipment for three schools incl. this one | correct |

**18 of 20 correct = 90% precision**, 95% Wilson interval about 70-97%. Both errors are a same-buyer, shared-distinctive-word collision between two sibling buildings (a hospital in the same trust, a branch library). Counting #10 as a duplicate, 17 distinct projects. Three of 20 first follow-ons are not furniture (equipment, IT, signage); ST01's "furniture" label overstates: 42 of 50 first follow-ons are CPV 39.

## What weakens the claim
- Hit rate and lag are still floors: pre-2025 notices are a thin sample (86 buildings in 8 years).
- Sharing a business ID merges organs that may buy independently (Osakidetza health areas, ELY centres, Helsinki city divisions, Spanish regional ministries). The title rule limits the damage but cannot remove it (error #5 above).
- Some buildings appear twice (a second construction notice for the same project): Tunesflaten, Cascais, Tromsø, Savoie, Clichy. Effective n is a few below the stated 86.
- Rates by type are small-n (23, 26, 37).

## Proposed registry change (for the lead to apply; `schema/` not edited)
```yaml
ST01:
  likelihood: { followed_up: "50/86", rate: 0.58, source: "furniture-relevant whole-building tenders started by 2024, same-project fit-out within 36 months; matcher_v3 (business ID or full name). Held-out 2022-23 starts: 11/20 (55%). A floor; older years are thin." }
  lag: { median_months: 22, iqr_months: [12.7, 28.5], n: 50, cap_months: 36, source: "notices.parquet, first construction notice -> first fit-out notice, matcher_v3. Held-out: median 28.5 mo (n=11); a narrow window did not beat a random one (6/20 vs 27% placebo), so state the horizon, not a date." }
  by_work_type:
    extension:  { followed_up: "19/26", median_lag_months: 20.9 }
    renovation: { followed_up: "14/37", median_lag_months: 23.5 }
    new_build:  { followed_up: "17/23", median_lag_months: 24.6 }
  matcher_v2:   # rename matcher_v3
    buyer: "same normalised business ID (country prefix, spaces, dashes stripped) OR same full normalised name; union-find over both"
```

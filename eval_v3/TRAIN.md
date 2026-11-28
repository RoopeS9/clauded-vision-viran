# eval_v3 train development: v3 route rules, coverage check, re-tender window

Written 2026-11-29 night, **train units only** (`units.json` split `train` + the forced-train case files Kamppi and Noodi).
No test unit was run or looked at. Code: `eval_v3/rules.py` (FROZEN_RULES docstring = the exact rules), `eval_v3/coverage.py`,
`eval_v3/retender_rules.py`, `eval_v3/train_eval.py`; tests `eval_v3/tests/test_rules.py` (`python -m pytest -q eval_v3/tests`: 118 passed).
Re-run: `python eval_v3/train_eval.py` (rows + scores in `eval_v3/.cache/train_eval_rows.json`), `python eval_v3/retender_rules.py calibrate`.

## Units and truth
- 111 train units with a truth file: 29 held-out buildings (truth `known_`, superseded by `r0_` for 9), Kamppi, Noodi, and 80
  population units (`rt_<unit_id>.json`). `known_ikaalinen_valkean_ruusun` is not run separately: the same building is
  `ikaalisten_valkean_ruusun_koulun_e220` with its own `rt_` truth (counted once).
- Truth: OPEN 18, FRAMEWORK_CALL_OFF 19, DPS 9, INSIDE_CONSTRUCTION_CONTRACT 1, LEASE 0; UNKNOWN 59, NOT_YET 5 (shown, not scored).
  Scored n = 47. "Silent" = scored units whose truth is not OPEN (no named open call): n = 29.
- Prediction date = completion − 12 months (units.json); the truth purchase's own procedures / notice ids (from the truth
  file) are excluded from the history; every lookup is date-guarded by the pipeline.
- Held-out units list few construction notices in units.json, so `train_eval.enrich_construction` adds their CPV-45 notices
  that name the building (hand-checked names, demolition/temporary/outdoor works excluded). Unit data only; rules unchanged.

## Train scores (frozen rules, n = 47 scored of 111)

| Predictor | Correct (scored) | Committed (all 111) | UNKNOWN share | Silent explained | OPEN right/said | DPS right/said | FW call-off right/said | INSIDE right/said | LEASE right/said |
|---|---|---|---|---|---|---|---|---|---|
| **v3** | **38/47** | 89/111 | 22/111 | **23/29** | 15/17 (0.88) | **7/7 (1.00)** | **16/18 (0.89)** | 0/1 | 0/0 |
| v2 (pipeline.predict_route) | 32/47 | 79/111 | 32/111 | 18/29 | 14/19 (0.74) | 5/5 (1.00) | 13/17 (0.76) | 0/0 | 0/0 |
| always-OPEN | 18/47 | 111/111 | 0/111 | 0/29 | 18/47 (0.38) | 0/0 | 0/0 | 0/0 | 0/0 |

- Recall v3: OPEN 15/18, DPS 7/9, FW 16/19, INSIDE 0/1. v2: 14/18, 5/9, 13/19, 0/1.
- On the 64 truth-UNKNOWN/NOT_YET units v3 said OPEN 23, FRAMEWORK_CALL_OFF 19, DPS 4, UNKNOWN 18 (v2: 16 / 19 / 3 / 26).
- v3 rule hits on scored units (right/fired): own_system 13/13, past_calloff 7/7, joint_central_named 3/5, own_calls 15/17,
  inside 0/1, none 0/4 (joint_central_used and lease never decided a scored unit).
- Sensitivity (not the score): adding the owner/user IDs verified in r0_log (`--ids-plus`: Kymen Tuki, Senaatti for Liminga,
  Tredu-Kiinteistöt/Tilapalvelut, Ähtäri city, SYK for Noodi) gives 39/47 (Liminga becomes DPS).
- Pre-registered pass criteria, on train: DPS precision 7/7 and FW precision 16/18 (≥ 0.6, ≥ 5 each: pass); silent explained
  23/29 vs always-OPEN 0/29 (pass). Test decides.

### v3 misses on train (9)
| Unit | Truth | v3 (rule) | Why missed |
|---|---|---|---|
| heldout_t2_liminga_koulukoti | DPS | OPEN (own_calls) | the school home's own earlier call; the Senaatti ID (Hansel DPS user) is not in units.json |
| hollolan_kankaan_koulun_ecb1 | DPS | UNKNOWN | no furniture notice by the buyer before the date |
| heldout_t1_pori_itaporin_paivakoti | FW call-off | OPEN (own_calls) | Sarastia's 2021/2022 "Irtokalusteet" notices are pre-eForms and list members only in an attachment |
| oriveden_rovastinkankaan_koulun_e8ed, ulvilan_friitalan_paivakoti_6285 | FW call-off | UNKNOWN | same: regional framework membership not visible in Hilma by the date |
| heldout_t1_tampere_lamminpaa | INSIDE | FW (joint_central_named) | "kalusteineen" is only in the final accounts, not in the construction notices; Tampere is a named Tuomi party |
| heldout_t2_oulu_saari | OPEN | FW (joint_central_named) | Monetra's framework names Oulu, but Oulu ran its own library call |
| ikaalisten_valkean_ruusun_koulun_e220 | OPEN | UNKNOWN | no furniture history before the date |
| kolarin_kolarin_monitoimitalo_964c | OPEN | INSIDE (inside) | construction notice: "asiakirjojen mukaisine kalusteineen ja varusteineen" (fixed furniture per drawings), furniture bought by own call |

## Rule order and the train evidence behind each choice
Order (first applicable wins): **inside → own_system → past_calloff → joint_central_used → joint_central_named → own_calls → lease → UNKNOWN**.
Variants run on the same 111 units (scored 47):

| Variant | Correct | OPEN prec | FW prec | DPS prec | Silent | Committed |
|---|---|---|---|---|---|---|
| **frozen** (named before own_calls, own calls any age, past "any") | **38** | 15/17 | 16/18 | 7/7 | 23/29 | 89 |
| named *after* own_calls | 37 | 16/21 | 14/14 | 7/7 | 21/29 | 89 |
| own calls only from the last 4 years | 37 | 14/16 | 16/17 | 7/7 | 23/29 | 82 |
| both of the above changes | 36 | 13/15 | 16/18 | 7/7 | 23/29 | 82 |
| past_mode "last", with the named-after order | 37 (identical to the named-after row: no scored unit changes) | | | | | |

1. **inside first** (building-specific statement beats buyer habit). Train support is weak: it fired once (Kolari, wrong: the
   phrase was "asiakirjojen mukaisine kalusteineen", furniture bought by own call) and the one INSIDE truth (Lamminpää) has the
   word only in the final accounts. Kept as the protocol rule; the negation guard (`NOT_INSIDE`, same sentence) comes from
   Ähtäri's construction notices ("seuraavat hankinnat ja erillisurakat: ... irtokalusteet"), truth OPEN. Fixed furniture
   ("kiintokalusteineen") never counts. Expect low precision on test.
2. **own_system before past call-offs** (v2 order): 13/13 right on train (Helsinki's own frameworks HEL 2021/2024 for 11
   Helsinki units incl. Kamppi). Two refinements from train:
   - own = `classify_notice` says *framework_setup*: Hansel DPS call-off awards carry the DPS flag and were read as Tuusula's
     "own DPS" before this.
   - **product line** (`covers_line`): Jyväskylä's own office framework ("HANK Toimistokalusteet") fired on 2 daycare units
     whose truth is DPS (Hansel); Lappeenranta's "Koulu-, päiväkoti- ja toimistokalusteet" on its library (truth OPEN); Tampere
     University foundation's "Toimistokalusteiden puitejärjestely" on Noodi (truth OPEN). With the line filter all four are right.
3. **past_calloff, PAST_MODE "any"** (the newest DPS/FW call-off among 4 years of awards): 7/7 on train (Tuusula, Nurmijärvi,
   Rovaniemi ×2, Vanha Vaasa, Jyväskylä ×2); "last" gives the same scored result, "any" kept (it is what the brief asks: past
   call-offs incl. DPS). One fix: a FW label whose only sign is a parent shared with exactly **one** other buyer is read as
   OPEN (OYS F: PPSHP → Pohjois-Pohjanmaan hyvinvointialue, the 2023 ID change; truth OPEN).
4. **joint_central_used** before named: a past call-off under the system is the strongest evidence of use; no scored unit
   reached it (past_calloff takes them first), kept for test.
5. **joint_central_named before own_calls**: Tuomi's eForms XML lists Tampere as a contracting party; Tampere's last own call
   was in 2020, and its truths are Tuomi mini-competitions (Kissanmaa, Ahvenisjärvi). Siilinjärvi (Sansia names it, life-cycle
   building, truth FW) also needs it. Cost: Oulu Saari (Monetra names Oulu, truth OPEN) and Lamminpää. Net +1 vs the other order.
6. **own_calls → OPEN**: 15/17.
7. **lease last**: on train the lease words fire on Hamina (leasing; truth UNKNOWN, furniture explicitly outside the lease per
   news), Kirkkonummi (elinkaarihanke; UNKNOWN), Siilinjärvi (elinkaari; truth FW via Sansia) and none with truth LEASE. Placed
   first it would be 0/1 on scored units, so it only decides when nothing else applies. "elinkaaritaloudellinen" / "elinkaarensa"
   (Pori) are excluded by the word list.
8. Central systems with **no** evidence of use (e.g. Hansel's DPSs, which cover every public buyer) never decide a route; they
   only make coverage "possible". Using "possible" as FW would have caught Orivesi/Ulvila but called every silent buyer FW.

## Coverage check on train
`covered` against the truth route (scored units): **yes**: 21 call-offs (DPS 5, FW 16), 3 OPEN, 1 INSIDE → 21/25 had a
call-off (0.84). **possible**: 7 call-offs (DPS 4, FW 3), 15 OPEN → 7/22. **no**: 0 units (Hansel's DPSs are active for
everyone). Truth UNKNOWN/NOT_YET: yes 33, possible 31.

## Re-tender window (`retender_rules.py`)
**Eligibility** (`eligible()`, applied inside `predict_window`; non-eligible units get `NOT_ELIGIBLE`): of the **114 train**
re-tender units, **18 are eligible**. Not eligible: 62 call-offs under a central system (title names it: "… Toimitilakalusteet
2021–2025 (DPS) …", "Luokka 1", "(DPS) - <purchase>"), 1 call-off by `classify_notice`, 22 not furniture by the product filter
(Rautakauppatuotteet, patjat, ICT …), 6 not indoor loose furniture (playground/park, kitchen), 5 cancellation notices.

**Lag** = framework end − publication of the buyer's next own furniture framework/DPS call (same buyer ID, contract notice,
framework/DPS flag or framework words, not a call-off, different procedure, published from set-up + 180 d to end + 730 d, same
product line by a shared content word of the titles). Calibrated on the eligible train units only:

| n eligible | re-tender call observed | lag p10 | lag p50 | lag p90 |
|---|---|---|---|---|
| 18 | **10** (8: no call found by 2026-11-28) | **−46 d** | **106 d** | **462 d** |

Window = [end − 462 d, end + 46 d], point = end − 106 d. All 18 eligible train units have an **assumed** end (publication + 4 y,
pre-eForms notices): no train unit with a stated end exists, so the RETENDER_IN_WINDOW class is calibrated on assumed ends too.

| Re-tender unit | Buyer | Framework | End (assumed) | Next own call | Notice | Lag d |
|---|---|---|---|---|---|---|
| 2859795-3_OLD-46636 | 2M-IT Oy | Toimistokalusteet ja muut kalustamiseen liittyvät tuotteet | 2024-05-20 | 2024-03-15 | EF-6973 | 66 |
| 2048903-4_OLD-46892 | Pieksämäen kaupunki | Maaselän ja Virtasalmen päiväkoti-koulujen kalusteet | 2024-05-20 | — | — | — |
| 0313471-7_OLD-49552 | Helsingin yliopisto | Toimistokalustehankinta | 2024-06-24 | 2024-03-07 | EF-6640 | 109 |
| 0124610-9_OLD-53861 | Vantaan kaupunki | Irtokalusteiden hankinta Vantaan ja Kauniaisten kaupungeille | 2024-09-16 | 2023-04-14 | OLD-125670 | 521 |
| 0149669-3_OLD-60295 | Lahden kaupunki | Lahden kaupungin kalusteiden puitesopimus | 2024-12-13 | 2023-09-15 | OLD-136514 | 455 |
| 0201256-6_OLD-62019 | Helsingin kaupunki | Kirjastokalusteet | 2025-01-14 | — | — | — |
| 0136167-6_OLD-66725 | Varsinais-Suomen erityishuoltopiiri | Kalustehankinnat/… KTO | 2025-03-07 | — | — | — |
| 0201256-6_OLD-66884 | Helsingin kaupunki | Varastokalusteet sekä teräksiset vaate- ja lokerokaapit | 2025-03-10 | 2024-11-28 | EF-17283 | 102 |
| 0201256-6_OLD-77532 | Helsingin kaupunginkanslia | Lastenkotien ja asumisharjoittelun kalusteiden yhteishankinta | 2025-06-25 | — | — | — |
| 0246246-0_OLD-77751 | Kansaneläkelaitos | Kelan toimistokalusteiden hankinta | 2025-06-26 | 2025-08-03 | EF-27866 | −38 |
| 0166906-4_OLD-81540 | Savonlinnan kaupunki | Kalusteet | 2025-09-11 | 2026-01-06 | EF-37487 | −117 |
| 0201256-6_OLD-81576 | Helsingin kaupunki | Toimisto- ja julkitilakalusteet | 2025-09-11 | 2024-09-18 | EF-14127 | 358 |
| 1567535-0_OLD-81705 | HUS | Toimistokalusteet | 2025-09-15 | — | — | — |
| 0245895-5_OLD-84972 | Oulun yliopisto | Kalusteet | 2025-10-28 | 2025-05-30 | EF-25436 | 151 |
| 0201256-6_OLD-85791 | Helsingin kaupunki | Oppilas- ja päiväkotikalusteiden yhteishankinta | 2025-11-11 | — | — | — |
| 0145076-7_OLD-94193 | Ålands Polismyndighet | Möbler Polishus Åland | 2026-02-26 | — | — | — |
| 2379058-6_OLD-101967 | Helsingin kaupungin asunnot Oy | Kerhotilojen kalusteet | 2026-05-26 | 2026-04-24 | EF-47257 | 32 |
| 0174666-4_OLD-102752 | Jyväskylän kaupunki | HANK Toimistokalusteet | 2026-06-05 | — | — | — |

Caveat: Helsinki's "Oppilas- ja päiväkotikalusteet" was probably re-tendered as "Kasvatuksen ja koulutuksen toimialan kohteille
hankittavien irtokalusteiden puitejärjestely" (EF-33394, 2025-11-06): the same-line word test misses it (no shared word), so it
is counted as "no call". On train, the window [end − 462, end + 46] contains 8 of the 10 observed calls by construction (p10–p90).

## Unresolved / limits
- INSIDE: no train evidence that the rule works (0/1 fired, 0/1 caught); LEASE never matched a LEASE truth (none exist on train).
- Regional frameworks whose members are listed only in attachments (Sarastia/Numera before 2026, KL-Kuntahankinnat, Monetra
  2022) cannot give "named" evidence; those buyers stay UNKNOWN or OPEN (Pori, Orivesi, Ulvila on train).
- Every unit has coverage "possible" or "yes" (Hansel's DPSs): "no" is never produced.
- The 4-year window, the active window (start ≤ as_of + 365 d, end ≥ as_of) and FRAMEWORK_YEARS = 4 are inherited from v2, not tuned.
- Truth UNKNOWN units get a committed v3 route in 46/64 cases; their correctness is unknown.
- Re-tender: n = 10 lags, all from assumed ends; wide window (≈ 17 months).

## Per-unit results (train, frozen rules)

| Unit | As of | Truth | v3 (rule) | v2 | Coverage |
|---|---|---|---|---|---|
| heldout_t1_rovaniemi_vaaranlampi | 2024-08-31 | DPS | DPS (past_calloff) ✓ | DPS | possible |
| heldout_t2_liminga_koulukoti | 2024-08-31 | DPS | OPEN (own_calls) ✗ | OPEN | possible |
| heldout_t3_nurmijarvi_lepsama | 2024-09-30 | DPS | DPS (past_calloff) ✓ | DPS | possible |
| heldout_t3_tuusula_riihikallio | 2024-10-31 | DPS | DPS (past_calloff) ✓ | DPS | yes |
| heldout_t4_vanha_vaasan_sairaala | 2024-11-30 | DPS | DPS (past_calloff) ✓ | DPS | yes |
| hollolan_kankaan_koulun_ecb1 | 2025-07-31 | DPS | UNKNOWN (none) ✗ | UNKNOWN | possible |
| jyvaskylan_keskustan_paivakotikoulu_8484 | 2025-06-26 | DPS | DPS (past_calloff) ✓ | FRAMEWORK_CALL_OFF | yes |
| jyvaskylan_kiviston_paivakoti_23a3 | 2025-06-26 | DPS | DPS (past_calloff) ✓ | FRAMEWORK_CALL_OFF | yes |
| rovaniemen_napsun_pienten_koulun_29ea | 2025-10-30 | DPS | DPS (past_calloff) ✓ | DPS | yes |
| heldout_t1_pori_itaporin_paivakoti | 2024-11-30 | FRAMEWORK_CALL_OFF | OPEN (own_calls) ✗ | OPEN | possible |
| heldout_t3_siilinjarvi_ahmo | 2024-12-31 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (joint_central_named) ✓ | UNKNOWN | yes |
| helsingin_ala_asteen_perusparannus_paivakoti_6635 | 2022-11-30 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_drumso_lagstadieskola_7b5c | 2025-05-08 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_grundskolan_norsen_75df | 2025-03-07 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_hoplaxskolan_e961 | 2023-11-30 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_kapylan_peruskoulu_6072 | 2024-07-28 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_malmin_peruskoulu_2e71 | 2024-09-30 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_oulunkylan_ala_asteen_koulu_4f9c | 2023-05-31 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_paivakoti_rusettipuisto_2b8b | 2025-07-31 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_paivakoti_tunturi_b34c | 2023-11-30 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_paivakoti_tuuli_5812 | 2025-08-31 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_stadin_ammattiopisto_5cf1 | 2024-11-27 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsingin_taivallahden_peruskoulun_a599 | 2023-10-31 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| helsinki_kamppi_thk | 2025-09-15 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (own_system) ✓ | FRAMEWORK_CALL_OFF | yes |
| oriveden_rovastinkankaan_koulun_e8ed | 2025-07-13 | FRAMEWORK_CALL_OFF | UNKNOWN (none) ✗ | UNKNOWN | possible |
| tampereen_ahvenisjarven_koulun_ab72 | 2025-05-25 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (joint_central_named) ✓ | OPEN | yes |
| tampereen_kissanmaan_koulun_c5aa | 2024-09-30 | FRAMEWORK_CALL_OFF | FRAMEWORK_CALL_OFF (joint_central_named) ✓ | OPEN | yes |
| ulvilan_friitalan_paivakoti_6285 | 2025-08-03 | FRAMEWORK_CALL_OFF | UNKNOWN (none) ✗ | UNKNOWN | possible |
| heldout_t1_tampere_lamminpaa | 2024-06-30 | INSIDE_CONSTRUCTION_CONTRACT | FRAMEWORK_CALL_OFF (joint_central_named) ✗ | OPEN | yes |
| heldout_t1_kouvola_inkeroinen | 2024-08-31 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| heldout_t1_lieto_keskuskoulu | 2025-04-30 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| heldout_t2_oulu_saari | 2024-11-30 | OPEN | FRAMEWORK_CALL_OFF (joint_central_named) ✗ | OPEN | yes |
| heldout_t2_oys_f | 2024-06-30 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| heldout_t4_ahtari_kampus | 2024-09-30 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| heldout_t4_lappeenranta_paakirjasto | 2024-09-30 | OPEN | OPEN (own_calls) ✓ | FRAMEWORK_CALL_OFF | yes |
| heldout_t4_uusikaupunki_kirjasto | 2024-04-30 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| ikaalisten_valkean_ruusun_koulun_e220 | 2025-09-30 | OPEN | UNKNOWN (none) ✗ | UNKNOWN | possible |
| inarin_inarin_koulu_119f | 2023-08-31 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| kolarin_kolarin_monitoimitalo_964c | 2024-10-03 | OPEN | INSIDE_CONSTRUCTION_CONTRACT (inside) ✗ | UNKNOWN | possible |
| kurikan_kaupungin_jyran_paivakoti_426a | 2025-07-30 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| merijarven_koivupuhdon_koulu_a7ee | 2025-03-31 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| mikkelin_etelainen_aluekoulu_20d0 | 2022-08-31 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| mikkelin_ristiinan_paivakoti_6e70 | 2022-12-01 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| noodi_research_hub | 2025-08-31 | OPEN | OPEN (own_calls) ✓ | FRAMEWORK_CALL_OFF | yes |
| ranuan_ranuan_ylakoulu_lukion_7d6c | 2023-10-31 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| sotkamon_sotkamon_lukion_c276 | 2024-10-31 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| teuvan_teuvan_kirjastorakennuksen_a2ef | 2025-07-31 | OPEN | OPEN (own_calls) ✓ | OPEN | possible |
| helsingin_paivakoti_kannelmaki_5a86 | 2025-08-30 | NOT_YET | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| jokilaaksojen_jokilaaksojen_koulutuskuntayhtyman_2e13 | 2024-10-31 | NOT_YET | UNKNOWN (none) | UNKNOWN | possible |
| suupohjan_kauhajoen_lukion_e2ba | 2025-07-31 | NOT_YET | DPS (own_system) | DPS | yes |
| vantaan_kivimaen_koulu_2a35 | 2025-04-15 | NOT_YET | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |
| varsinais_suomen_paraisten_pelastusasema_553f | 2024-12-31 | NOT_YET | OPEN (own_calls) | OPEN | possible |
| aanekosken_koulunmaen_yhtenaiskoulu_71f5 | 2023-12-17 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| espoon_eestinkallion_koulun_96a5 | 2023-08-02 | UNKNOWN | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| espoon_tahystajan_paivakoti_5aa1 | 2023-09-30 | UNKNOWN | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| espoon_viherkallion_paivakoti_f793 | 2023-06-30 | UNKNOWN | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| etela_karjalan_imatran_kampus_fb6e | 2025-05-29 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| hameenlinnan_verkatehtaan_opistotalon_218f | 2024-12-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| haminan_pyhallon_koulun_999a | 2024-12-31 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| heldout_t1_hamina_neuvotonkoulu | 2024-08-31 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| heldout_t1_janakkala_tervakoski | 2024-07-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| heldout_t1_lempaala_saaksjarvi | 2024-07-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| heldout_t1_oulu_tuira | 2024-08-31 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | OPEN | yes |
| heldout_t1_ylojarvi_valo | 2025-07-31 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes |
| heldout_t2_astra_abo | 2024-09-30 | UNKNOWN | DPS (past_calloff) | DPS | yes |
| heldout_t2_loviisa_pelastusasema | 2024-09-30 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| heldout_t2_tampere_virastotalo | 2025-06-30 | UNKNOWN | OPEN (own_calls) | OPEN | yes |
| heldout_t2_turku_paihde | 2024-09-30 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| heldout_t3_kirkkonummi_gesterby | 2024-12-31 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| heldout_t3_kokkola_piispanmaki | 2024-10-31 | UNKNOWN | DPS (past_calloff) | DPS | yes |
| heldout_t3_ylojarvi_kuru | 2024-12-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| heldout_t4_karhula_paloasema | 2024-08-31 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes |
| heldout_t4_toholampi_paloasema | 2025-06-30 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes |
| helsingin_aurinkolahden_peruskoulu_f29d | 2023-12-20 | UNKNOWN | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| helsingin_konepajan_lukion_6239 | 2024-07-31 | UNKNOWN | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| helsingin_kontulan_pelastusasema_5a06 | 2023-12-31 | UNKNOWN | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| isonkyron_isonkyron_hoivaosaston_a744 | 2022-09-29 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| jyvaskylan_cygnaeuksen_koulun_d7a1 | 2022-08-31 | UNKNOWN | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |
| jyvaskylan_lohikosken_paivakoti_6aae | 2024-06-27 | UNKNOWN | DPS (past_calloff) | FRAMEWORK_CALL_OFF | yes |
| kempeleen_kempeleen_ketolanperan_moduulikoulu_f8bd | 2023-08-02 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes |
| kempeleen_ketolanperan_koulun_067f | 2024-02-28 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes |
| kempeleen_kirkonkylan_monitoimitalo_9a4d | 2022-10-31 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes |
| kempeleen_linnakankaan_moduulikoulu_0cf7 | 2022-10-20 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes |
| kempeleen_ylikylan_koulu_b712 | 2024-10-15 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | UNKNOWN | yes |
| loviisan_loviisan_paivakoti_cf00 | 2024-10-30 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| mantta_vilppulan_mantan_savosenmaenkoulun_809c | 2023-08-08 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| naantalin_kalevanniemen_kampus_ecbb | 2025-06-30 | UNKNOWN | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |
| paijat_hameen_paijat_hameen_keskussairaala_2716 | 2022-08-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| perustettavan_liikelaitos_matinkylan_lukio_d45f | 2022-12-31 | UNKNOWN | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| pirkkalan_kirkonkylan_koulun_8c9a | 2022-01-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| pyhajoen_pyhajoen_sote_aseman_deb6 | 2025-06-30 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| raision_kuloistenniityn_paivakoti_a8f1 | 2024-12-20 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| riihimaen_jukolan_koulun_152d | 2024-05-30 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| saarijarven_saarijarven_koulu_ded0 | 2023-12-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| siilinjarven_siilinkosken_paivakoti_d9ab | 2022-03-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| simon_maksniemen_vanhimman_koulun_1fa8 | 2022-12-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| sotkamon_sotkamon_sotekeskus_225e | 2024-09-30 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| stara_roihuvuoren_monipuolinen_palvelukeskus_3d9d | 2023-10-31 | UNKNOWN | FRAMEWORK_CALL_OFF (own_system) | FRAMEWORK_CALL_OFF | yes |
| tampereen_nekalan_koulun_5491 | 2024-11-28 | UNKNOWN | FRAMEWORK_CALL_OFF (joint_central_named) | OPEN | yes |
| turun_sirkkalan_koulu_7f3a | 2022-05-09 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| uudenkaupungin_kalannin_koulun_fead | 2024-12-15 | UNKNOWN | OPEN (own_calls) | OPEN | possible |
| vaasan_isolahden_koulun_7384 | 2025-07-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| vaasan_kasarmialueen_paivakoti_e12f | 2025-02-28 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| vaasan_palosaaren_paivakoti_a150 | 2025-07-31 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| valkeakosken_valkeakosken_ammattiopiston_7618 | 2022-07-24 | UNKNOWN | UNKNOWN (none) | UNKNOWN | possible |
| vantaan_jokiniemen_yhtenaiskoulu_0ae5 | 2022-12-13 | UNKNOWN | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |
| vantaan_karhunkierroksen_paivakoti_b734 | 2025-03-11 | UNKNOWN | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |
| vantaan_kelokuusen_paivakoti_88bb | 2022-11-30 | UNKNOWN | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |
| vantaan_kytopuiston_koulu_ca07 | 2024-06-12 | UNKNOWN | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |
| vantaan_lentolan_paivakoti_bc17 | 2024-11-27 | UNKNOWN | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |
| vantaan_simonkallion_koulu_9537 | 2024-11-29 | UNKNOWN | OPEN (own_calls) | FRAMEWORK_CALL_OFF | yes |

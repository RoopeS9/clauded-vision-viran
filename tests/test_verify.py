"""Each test breaks one rule on a known-good case and checks that the verifier catches it."""
import copy
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import verify  # noqa: E402

_CANDIDATES = [os.environ.get("VIRAN_DATASET", ""),
               os.path.join(ROOT, "..", "Data", "win-before-the-tender-drops", "data", "notices.parquet"),
               "/home/user/data/win-before-the-tender-drops/data/notices.parquet"]
DATASET = next((p for p in _CANDIDATES if p and os.path.exists(p)), _CANDIDATES[1])


@pytest.fixture(scope="module")
def ctx():
    return verify.build_context(None)


def load(name):
    with open(os.path.join(ROOT, "schema", "examples", name)) as f:
        return json.load(f)


@pytest.fixture
def alter():
    return load("alter_do_chao_school.json")


@pytest.fixture
def neu():
    return load("neumarkt_fire_station.json")


def codes(findings, level="FAIL"):
    return {f.code for f in findings if f.level == level}


# --- the good cases pass ---

def test_examples_have_no_failures(ctx, alter, neu):
    assert codes(verify.verify_case(alter, ctx)) == set()
    assert codes(verify.verify_case(neu, ctx)) == set()


def test_registry_passes(ctx):
    assert verify.check_registry(ctx.registry) == []


# --- each broken rule is caught ---

def test_schema_violation(ctx, alter):
    alter["evidence"][0]["date_basis"] = "a hunch"
    assert "C01" in codes(verify.verify_case(alter, ctx))


def test_dangling_reference(ctx, alter):
    alter["signals"][0]["evidence_ids"] = ["ev_does_not_exist"]
    assert "C02" in codes(verify.verify_case(alter, ctx))


def test_unknown_signal_type(ctx, alter):
    alter["signals"][0]["signal_type"] = "ST99"
    assert "C03" in codes(verify.verify_case(alter, ctx))


def test_knowable_at_must_match_evidence(ctx, alter):
    alter["signals"][0]["knowable_at"] = "2024-01-01"
    assert "C04" in codes(verify.verify_case(alter, ctx))


def test_retrieved_before_published(ctx, alter):
    alter["evidence"][0]["retrieved_at"] = "2020-01-01"
    assert "C05" in codes(verify.verify_case(alter, ctx))


def test_future_evidence_is_rejected(ctx, neu):
    # predicting as of 2023 with a signal that only became knowable in 2026
    neu["predictions"][0]["signal_ids"] = ["sig_neu_completion", "sig_neu_interior_trades"]
    assert "C06" in codes(verify.verify_case(neu, ctx))


def test_page_metadata_date_fails_in_test_split(ctx, alter):
    assert "C07" not in codes(verify.verify_case(alter, ctx))  # only a warning for worked examples
    alter["split"] = "test"
    assert "C07" in codes(verify.verify_case(alter, ctx))


def test_hypothesis_rule_cannot_be_scored(ctx, neu):
    neu["split"] = "test"
    assert "C08" in codes(verify.verify_case(neu, ctx))


def test_window_rule_must_name_a_used_signal(ctx, alter):
    alter["predictions"][0]["window_basis"] = "ST05: contract end + 13..29 months"
    assert "C08" in codes(verify.verify_case(alter, ctx))


def test_window_must_use_frozen_registry_lag(ctx, alter):
    p = alter["predictions"][0]
    p["window_basis"] = "ST01: construction call + 8..23 months"
    p["window"] = {"earliest": "2025-04-09", "latest": "2026-07-09"}
    assert "C10" in codes(verify.verify_case(alter, ctx))


def test_window_dates_must_follow_the_rule(ctx, alter):
    alter["predictions"][0]["window"]["latest"] = "2027-06-30"  # widened by hand
    assert "C10" in codes(verify.verify_case(alter, ctx))


def test_hit_must_be_inside_window(ctx, alter):
    o = alter["outcomes"][0]
    o["first_published_at"] = "2027-03-01"
    o["lead_days"] = 934
    assert "C11" in codes(verify.verify_case(alter, ctx))


def test_lead_days_are_recomputed(ctx, alter):
    alter["outcomes"][0]["lead_days"] = 999
    assert "C11" in codes(verify.verify_case(alter, ctx))


def test_no_miss_before_window_closes(ctx, alter):
    alter["outcomes"][0] = {"prediction_id": "pre_alt_furniture", "status": "miss", "checked_at": "2026-11-28"}
    assert "C11" in codes(verify.verify_case(alter, ctx))


def test_framework_excuse_needs_st09(ctx, alter):
    alter["outcomes"][0] = {"prediction_id": "pre_alt_furniture", "status": "covered_by_framework"}
    assert "C11" in codes(verify.verify_case(alter, ctx))


def test_triage_light_must_follow_rule(ctx, neu):
    neu["predictions"][0]["triage"] = [{
        "as_of": "2023-09-22", "supplier_profile": "sup_demo_furniture_bavaria", "stage_level": "L4",
        "timing_anchor": "completion_date", "expected_call": "2026-08-31",
        "light": "green",  # 35 months out: the rule says yellow
        "reason": "hand-placed",
    }]
    assert "C14" in codes(verify.verify_case(neu, ctx))
    neu["predictions"][0]["triage"][0]["light"] = "yellow"
    assert "C14" not in codes(verify.verify_case(neu, ctx))


def test_triage_green_inside_runway(ctx, neu):
    neu["predictions"][0]["triage"] = [{
        "as_of": "2026-04-01", "supplier_profile": "sup_demo_furniture_bavaria", "stage_level": "L4",
        "expected_call": "2026-08-31", "light": "green", "reason": "5 months out",
    }]
    assert "C14" not in codes(verify.verify_case(neu, ctx))


def test_triage_stays_green_while_window_open(ctx, neu):
    # expected_call has passed but the window (to 2026-11-30) is still open: act now, not red
    neu["predictions"][0]["triage"] = [{
        "as_of": "2026-10-01", "supplier_profile": "sup_demo_furniture_bavaria", "stage_level": "L4",
        "expected_call": "2026-08-31", "light": "green", "reason": "window open, no call yet",
    }]
    assert "C14" not in codes(verify.verify_case(neu, ctx))
    neu["predictions"][0]["triage"][0]["light"] = "red"
    assert "C14" in codes(verify.verify_case(neu, ctx))


def test_triage_red_once_window_closed(ctx, neu):
    neu["predictions"][0]["triage"] = [{
        "as_of": "2026-12-15", "supplier_profile": "sup_demo_furniture_bavaria", "stage_level": "L4",
        "expected_call": "2026-08-31", "light": "red", "reason": "window closed",
    }]
    assert "C14" not in codes(verify.verify_case(neu, ctx))


def test_registry_calibrated_needs_source(ctx):
    reg = copy.deepcopy(ctx.registry)
    reg["ST02"]["status"] = "calibrated"
    reg["ST02"]["lag"] = {"months_before_completion": [0, 9]}
    assert "R03" in codes(verify.check_registry(reg))


def test_scorecard_ignores_worked_examples(alter, neu):
    assert "no 'test' cases" in verify.scorecard([alter, neu])
    alter["split"] = "test"
    assert "hit 3" in verify.scorecard([alter, neu])


# --- dataset cross-check (skipped when the parquet isn't present) ---

needs_data = pytest.mark.skipif(not os.path.exists(DATASET), reason="dataset not downloaded")


@needs_data
def test_dataset_examples_match():
    ctx = verify.build_context(DATASET)
    for name in ("alter_do_chao_school.json", "neumarkt_fire_station.json"):
        assert "C12" not in codes(verify.verify_case(load(name), ctx)), name


@needs_data
def test_dataset_catches_wrong_notice(alter):
    ctx = verify.build_context(DATASET)
    alter["outcomes"][0]["matched_notice_refs"] = ["ted:PT:000000-2026"]
    assert "C12" in codes(verify.verify_case(alter, ctx))


@needs_data
def test_dataset_catches_wrong_category(alter):
    ctx = verify.build_context(DATASET)
    alter["predictions"][0]["expected"]["cpv_division"] = "33"  # claims medical, notice is furniture
    assert "C12" in codes(verify.verify_case(alter, ctx))


def test_local_date_uses_the_notice_country_timezone():
    """Portugal's BASE register: '09/08/2024' is stored as 2024-08-08T23:00Z. The notice date is the local one."""
    import datetime as dt
    ts = dt.datetime(2024, 8, 8, 23, 0, tzinfo=dt.timezone.utc)
    assert verify.local_date(ts, "PT") == dt.date(2024, 8, 9)
    assert verify.local_date(ts, None) == dt.date(2024, 8, 8)       # unknown country: UTC date
    ted = dt.datetime(2026, 9, 28, 0, 0, tzinfo=dt.timezone.utc)    # TED rows are midnight UTC
    assert verify.local_date(ted, "PT") == dt.date(2026, 9, 28)
    assert verify.local_date(ted, "FI") == dt.date(2026, 9, 28)
    late = dt.datetime(2025, 12, 21, 22, 30, tzinfo=dt.timezone.utc)  # 00:30 next day in Helsinki
    assert verify.local_date(late, "FI") == dt.date(2025, 12, 22)


@needs_data
def test_dataset_utc_shift_is_not_a_false_failure(alter):
    """Regression: the Alter do Chao call (9 Aug 2024) and furniture notice (1 Jun 2026) must match the dataset."""
    ctx = verify.build_context(DATASET)
    assert "C12" not in codes(verify.verify_case(alter, ctx))


@needs_data
def test_dataset_still_catches_a_one_day_error(alter):
    ctx = verify.build_context(DATASET)
    alter["evidence"][1]["published_at"] = "2024-08-10"
    alter["evidence"][1]["retrieved_at"] = "2026-11-28"
    assert "C12" in codes(verify.verify_case(alter, ctx))


# --- C16: quotes must appear in the saved source ---

def _quote_case(alter, excerpt, fact_quote=None):
    ev = alter["evidence"][0]
    ev["retrieved_via"] = "parallel"
    ev["snapshot"] = "tests/fixtures/peab_ikaalinen.txt"
    ev["excerpt"] = excerpt
    ev["facts"] = [{"key": "expected_completion", "value": "2026-11-30", "quote": fact_quote}] if fact_quote else []
    return alter


def test_quote_found_passes(ctx, alter):
    case = _quote_case(alter, "Projekti käynnistyy syksyllä 2025 ja valmistuu syksyllä 2026.",
                       "Urakkasumma on 4,8 miljoonaa euroa.")
    assert "C16" not in codes(verify.verify_case(case, ctx))


def test_quote_with_ellipsis_passes(ctx, alter):
    case = _quote_case(alter, "Toteutamme Ikaalisten kaupungille ... Urakkasumma on 4,8 miljoonaa euroa.")
    assert "C16" not in codes(verify.verify_case(case, ctx))


def test_invented_quote_fails(ctx, alter):
    case = _quote_case(alter, "Projekti valmistuu keväällä 2026.")  # the source says autumn
    assert "C16" in codes(verify.verify_case(case, ctx))


def test_altered_number_fails(ctx, alter):
    case = _quote_case(alter, "Projekti käynnistyy syksyllä 2025 ja valmistuu syksyllä 2026.",
                       "Urakkasumma on 5,8 miljoonaa euroa.")
    assert "C16" in codes(verify.verify_case(case, ctx))


def test_missing_snapshot_fails_in_test_split(ctx, alter):
    ev = alter["evidence"][0]
    ev["retrieved_via"] = "parallel"
    ev.pop("snapshot", None)
    assert "C16" not in codes(verify.verify_case(alter, ctx))  # warning for worked examples
    alter["split"] = "test"
    assert "C16" in codes(verify.verify_case(alter, ctx))


# --- C17: a money value must be stated in its quote ---

@pytest.mark.parametrize("quote,value,ok", [
    ("Urakkasumma on 4,8 miljoonaa euroa.", "4800000", True),
    ("Korotettu hankebudjetti on 9,95 Me", "9950000", True),
    ("kokonaishintaan 14 815 000 € alv 0 %.", "14815000", True),
    ("Urakkasumma on lähes viisi miljoonaa euroa.", "5000000", True),
    ("Kaupunginhallitus on kuitenkin päättänyt esittää kaupunginvaltuustolle (Kaupunginhallitus, § 149, 19.05.2025),", "9950000", False),
])
def test_money_value_must_be_in_quote(ctx, alter, quote, value, ok):
    ev = alter["evidence"][0]
    ev.update({"retrieved_via": "parallel", "snapshot": "tests/fixtures/money.txt", "excerpt": quote,
               "facts": [{"key": "budget_eur", "value": value, "quote": quote}]})
    path = os.path.join(ROOT, "tests", "fixtures", "money.txt")
    with open(path, "w") as f:
        f.write(quote + "\n")
    warned = "C17" in codes(verify.verify_case(alter, ctx), level="WARN")
    assert warned is (not ok)


# --- industry playbooks ---

import yaml  # noqa: E402


@pytest.fixture
def playbook_ctx(ctx):
    with open(verify.INDUSTRY_SCHEMA_PATH) as f:
        schema = json.load(f)
    with open(verify.POSITIONS_PATH) as f:
        positions = yaml.safe_load(f)
    return ctx.registry, positions, schema


def load_playbook(name):
    with open(os.path.join(ROOT, "industries", name)) as f:
        return yaml.safe_load(f)


@pytest.mark.parametrize("name", ["furniture.yaml", "lab_equipment.yaml"])
def test_playbooks_pass(playbook_ctx, name):
    assert codes(verify.check_industry(load_playbook(name), *playbook_ctx)) == set()


def test_used_family_needs_a_clock(playbook_ctx):
    ind = load_playbook("furniture.yaml")
    ind["positions"][0]["families"][1]["clocks"] = []
    assert "I04" in codes(verify.check_industry(ind, *playbook_ctx))


def test_calibrated_clock_must_match_registry(playbook_ctx):
    ind = load_playbook("furniture.yaml")
    st01 = [c for c in ind["positions"][0]["families"][1]["clocks"] if c["signal"] == "ST01"][0]
    st01["window_months"] = [6, 18]
    assert "I07" in codes(verify.check_industry(ind, *playbook_ctx))


def test_hypothesis_signal_cannot_be_called_calibrated(playbook_ctx):
    ind = load_playbook("furniture.yaml")
    st02 = [c for c in ind["positions"][0]["families"][1]["clocks"] if c["signal"] == "ST02"][0]
    st02["status"] = "calibrated"
    assert "I07" in codes(verify.check_industry(ind, *playbook_ctx))


def test_framework_loop_needs_expiry(playbook_ctx):
    ind = load_playbook("furniture.yaml")
    exp = ind["positions"][0]["families"][2]
    exp.update({"used": False, "signals": [], "clocks": []})
    assert "I08" in codes(verify.check_industry(ind, *playbook_ctx))


def test_unknown_position(playbook_ctx):
    ind = load_playbook("furniture.yaml")
    ind["positions"][0]["position"] = "wizard"
    assert "I02" in codes(verify.check_industry(ind, *playbook_ctx))


# --- Noodi lead case: a Hilma notice that is not in the dataset sample is proven from a saved API snapshot ---

def load_case(name):
    with open(os.path.join(ROOT, "cases", name)) as f:
        return json.load(f)


@pytest.fixture
def noodi():
    return load_case("noodi_research_hub.json")


def test_noodi_case_has_no_failures(ctx, noodi):
    assert codes(verify.verify_case(noodi, ctx)) == set()


def test_noodi_numbers_are_the_ones_we_state(noodi):
    p = {x["id"]: x for x in noodi["predictions"]}
    assert p["pre_noo_furniture_st02"]["window"] == {"earliest": "2025-03-31", "latest": "2025-12-31"}   # FI round-2 window
    out = {o["prediction_id"]: o for o in noodi["outcomes"]}
    assert out["pre_noo_furniture_st02"]["status"] == "hit" and out["pre_noo_furniture_st02"]["lead_days"] == 593
    assert p["pre_noo_labequip_st02"]["window"] == {"earliest": "2025-11-30", "latest": "2026-08-31"}   # CPV 38: default 0..9
    assert out["pre_noo_labequip_st02"]["status"] == "hit"
    assert out["pre_noo_labequip_st02"]["lead_days"] == 679
    assert len(out["pre_noo_labequip_st02"]["matched_notice_refs"]) == 9


def test_offline_notice_is_read_from_the_snapshot(noodi):
    got = verify.offline_notice(noodi, "hilma:FI:37017_20251221")
    assert isinstance(got, dict) and str(got["date"]) == "2025-12-21" and "39180000" in got["cpvs"]


def test_offline_notice_wrong_date_in_ref_is_refused(noodi):
    assert isinstance(verify.offline_notice(noodi, "hilma:FI:37017_20251222"), str)


def test_offline_notice_unknown_id_is_refused(noodi):
    assert isinstance(verify.offline_notice(noodi, "hilma:FI:99999_20251221"), str)


def test_offline_notice_needs_the_evidence_record(noodi):
    noodi["evidence"] = [e for e in noodi["evidence"] if e["id"] != "ev_noo_call_37017"]
    assert isinstance(verify.offline_notice(noodi, "hilma:FI:37017_20251221"), str)


def test_offline_notice_only_for_hilma_refs(noodi):
    assert isinstance(verify.offline_notice(noodi, "ted:FI:000000-2026"), str)


@needs_data
def test_noodi_dataset_check_warns_but_does_not_fail(noodi):
    ctx = verify.build_context(DATASET)
    found = verify.verify_case(noodi, ctx)
    assert "C12" not in codes(found)
    assert any(f.code == "C12" and f.level == "WARN" and "37017" in f.msg for f in found)


@needs_data
def test_noodi_off_dataset_notice_without_proof_still_fails(noodi):
    ctx = verify.build_context(DATASET)
    noodi["evidence"] = [e for e in noodi["evidence"] if e["id"] != "ev_noo_call_37017"]
    assert "C12" in codes(verify.verify_case(noodi, ctx))


@needs_data
def test_noodi_wrong_cpv_on_off_dataset_notice_fails(noodi):
    ctx = verify.build_context(DATASET)
    noodi["predictions"][0]["expected"]["cpv_division"] = "33"
    assert "C12" in codes(verify.verify_case(noodi, ctx))


def test_money_in_quote_noodi_award_total(ctx, noodi):
    ev = next(e for e in noodi["evidence"] if e["id"] == "ev_noo_award_61695")
    ev["facts"][0]["value"] = "296600"  # a number the quote does not state
    assert any(f.code == "C17" for f in verify.verify_case(noodi, ctx))


# ---------- ST02 per-country override (Finnish round-2 window) ----------

def load_case(name):
    with open(os.path.join(ROOT, "cases", name)) as f:
        return json.load(f)


@pytest.fixture
def ika():
    return load_case("ikaalinen_school.json")


def test_registry_window_picks_country_override(ctx):
    st02 = ctx.registry["ST02"]
    assert verify.registry_window(st02, -1, "FI", "39") == (0, 12)    # window v2, promoted 29 Nov 2026
    assert verify.superseded_windows(st02, -1, "FI", "39") == [(8, 17)]
    assert verify.superseded_windows(st02, -1, "FI", "38") == []
    assert verify.registry_window(st02, -1, "FI", "38") == (0, 9)     # fitted on furniture only
    assert verify.registry_window(st02, -1, "FI") == (0, 9)           # no CPV given: default
    assert verify.registry_window(st02, -1, "DE", "39") == (0, 9)
    assert verify.registry_window(st02, -1, None, "39") == (0, 9)
    assert verify.registry_window(st02, -1) == (0, 9)
    assert verify.registry_window(ctx.registry["ST01"], +1, "FI") == tuple(ctx.registry["ST01"]["lag"]["iqr_months"])


def test_st02_stays_hypothesis_and_records_round_one_failure(ctx):
    st02 = ctx.registry["ST02"]
    assert st02["status"] == "hypothesis"
    assert "1/17" in " ".join(st02["history"])
    assert st02["lag"]["by_country"]["FI"]["source"]


def test_fi_case_made_with_superseded_8_to_17_is_history_not_a_failure(ctx, ika):
    p = next(p for p in ika["predictions"] if p["id"] == "pre_ika_furniture")
    assert "minus 8..17 months" in p["window_basis"]
    assert (p["window"]["earliest"], p["window"]["latest"]) == ("2025-06-30", "2026-03-30")
    found = verify.verify_case(ika, ctx)
    assert not codes(found)                                               # no FAIL
    assert any(f.level == "WARN" and f.code == "C10" and "superseded" in f.msg for f in found)


def test_fi_case_with_window_v2_passes_c10(ctx, ika):
    p = next(p for p in ika["predictions"] if p["id"] == "pre_ika_furniture")
    p["window_basis"] = "ST02: expected completion (autumn 2026) minus 0..12 months"
    p["window"] = {"earliest": "2025-11-30", "latest": "2026-11-30"}
    found = [f for f in verify.verify_case(ika, ctx) if f.code == "C10"]
    assert not [f for f in found if f.level == "FAIL"], found
    assert not [f for f in found if "superseded" in f.msg]


def test_de_case_still_uses_0_to_9(ctx, neu):
    p = neu["predictions"][0]
    assert neu["project"]["buyer"]["country"] == "DE" and "minus 0..9 months" in p["window_basis"]
    assert "C10" not in codes(verify.verify_case(neu, ctx))


def test_fi_case_with_default_window_now_fails_c10(ctx, ika):
    p = next(p for p in ika["predictions"] if p["id"] == "pre_ika_furniture")
    p["window_basis"] = "ST02: expected completion (autumn 2026) minus 0..9 months"
    p["window"] = {"earliest": "2026-02-28", "latest": "2026-11-30"}
    fails = [f.msg for f in verify.verify_case(ika, ctx) if f.level == "FAIL" and f.code == "C10"]
    assert fails and "0..12" in fails[0]


def test_de_case_with_fi_window_fails_c10(ctx, neu):
    p = neu["predictions"][0]
    p["window_basis"] = "ST02: expected completion (autumn 2026) minus 8..17 months"
    assert "C10" in codes(verify.verify_case(neu, ctx))


def test_country_override_needs_a_source(ctx):
    reg = copy.deepcopy(ctx.registry)
    del reg["ST02"]["lag"]["by_country"]["FI"]["source"]
    assert "R04" in codes(verify.check_registry(reg))


def test_noodi_lab_equipment_uses_default_window_furniture_uses_fi(ctx, noodi):
    p = {x["id"]: x for x in noodi["predictions"]}
    assert "minus 8..17" in p["pre_noo_furniture_st02"]["window_basis"] and "minus 0..9" in p["pre_noo_labequip_st02"]["window_basis"]
    assert "C10" not in codes(verify.verify_case(noodi, ctx))


def test_fi_lab_equipment_with_fi_window_fails_c10(ctx, noodi):
    p = next(x for x in noodi["predictions"] if x["id"] == "pre_noo_labequip_st02")
    p["window_basis"] = "ST02: expected completion (summer 2026) minus 8..17 months"
    p["window"] = {"earliest": "2025-03-31", "latest": "2025-12-31"}
    assert "C10" in codes(verify.verify_case(noodi, ctx))


def test_override_needs_cpv_divisions(ctx):
    reg = copy.deepcopy(ctx.registry)
    del reg["ST02"]["lag"]["by_country"]["FI"]["cpv_divisions"]
    assert "R04" in codes(verify.check_registry(reg))

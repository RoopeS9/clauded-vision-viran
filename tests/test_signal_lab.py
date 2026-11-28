"""Signal lab tests on a tiny synthetic dataset: leakage guard, closed-window refusal, precision/recall arithmetic."""
import copy, datetime as dt, json, os, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import signal_lab as S  # noqa: E402

D = dt.date
WORDS = lambda i: [("".join(chr(97 + (i * m // 26 ** k) % 26) for k in range(6)) + "x")[:7] for m in (7, 11, 13)]
CAP = 400


def title(i, kind):
    return f"{kind} " + " ".join(WORDS(i + 100))          # three shared 6-char stems per project


def notice(tid, typ, d, buyer, cpv, ttl):
    return dict(tender_id=tid, notice_type=typ, d=d, country="FI", title=ttl, descr="", buyer_name=buyer, buyer_id=None,
                cpv_codes=[cpv], lots=None, ted_fields=None)


def project(i, trig_date, lag, buyer=None):
    b = buyer or f"Buyer number {chr(97 + i % 26)}{chr(97 + i // 26)} authority"
    out = [notice(f"t{i}", "competition", trig_date, b, "45210000", title(i, "construction"))]
    if lag is not None:
        out.append(notice(f"f{i}", "competition", trig_date + dt.timedelta(days=lag), b, "39100000", title(i, "furniture")))
    return out


def dataset():
    """Train: 12 projects, lags 250..360 step 10. Test (2020): 6 hits (lag 300), 2 late (lag 380), 2 never followed,
    plus 2 unrelated furniture calls by buyers that never raised an alert. Dataset ends 2023-01-01."""
    n = []; i = 0
    for k in range(12):
        n += project(i, D(2018, 1, 10) + dt.timedelta(days=20 * k), 250 + 10 * k); i += 1
    for k in range(6):
        n += project(i, D(2020, 2, 1) + dt.timedelta(days=15 * k), 300); i += 1
    for k in range(2):
        n += project(i, D(2020, 6, 1) + dt.timedelta(days=15 * k), 380); i += 1
    for k in range(2):
        n += project(i, D(2020, 8, 1) + dt.timedelta(days=15 * k), None); i += 1
    for k in range(2):  # distractors: furniture calls, buyers without a construction notice
        n.append(notice(f"x{k}", "competition", D(2020, 12, 1 + k), f"Other buyer {k}z", "39100000", "tables and chairs"))
    n.append(notice("end", "modification", D(2023, 1, 1), "Someone Else", "39100000", "end marker"))
    return n


def spec(**over):
    sp = dict(id="synthetic", name="synthetic", hypothesis="", registry_status="hypothesis",
              trigger=dict(notice_types=["competition"], cpv_prefixes=["45"], exclude_cpv_prefixes=[], title_regex=None,
                           title_regex_or_cpv_prefixes=[], title_exclude_regex=None, work_type=None, first_per_buyer=False,
                           anchor="notice_date", include_max_renewals=False, cpv_scope="notice"),
              follow_on=dict(notice_types=["competition"], cpv_prefixes=["39"], match_exclude_code_prefixes=[],
                             exclude_cpv_prefixes=["45"], cpv_scope="notice"),
              linkage=dict(buyer="matcher_v3", same_cpv_division=False, project="title_tokens", primary="project"),
              horizon=dict(min_lag_days=20, max_lag_days=CAP), window=dict(mode="fitted", quantiles=[0.1, 0.9], min_train_followed=10),
              observable_from=None,
              split=dict(train=dict(first=None, last="2019-12-31"), test=dict(first="2020-01-01", last="auto")),
              renewals_diagnostic=False)
    for k, v in over.items():
        sp[k] = v
    return sp


def lab(notices=None, sp=None):
    return S.Lab(sp or spec(), S.Corpus(notices or dataset()))


def test_precision_recall_arithmetic(tmp_path):
    L = lab(); fz, _ = L.freeze(out_dir=str(tmp_path)); R = L.score(out_dir=str(tmp_path))
    lo, hi = fz["fit"]["lo"], fz["fit"]["hi"]
    assert 250 < lo < 300 and 300 < hi < 380          # fitted p10..p90 of lags 250..360 contains 300, excludes 380
    P = R["primary"]
    assert (P["n_alerts"], P["hits"]) == (10, 6)       # 6 in window, 2 late, 2 never followed
    assert P["precision"] == pytest.approx(0.6)
    w = S.wilson(6, 10); assert P["precision_wilson"] == pytest.approx(w)
    assert P["median_lead_days"] == 300
    assert (P["recall_foreseen"], P["recall_universe"]) == (6, 10)       # 8 linked follow-ons + 2 distractors
    assert (P["recall_buyers_foreseen"], P["recall_buyers_universe"]) == (6, 8)
    assert P["placebo_shuffled_buyer"] == 0.0           # another buyer's calls never share this project's title words
    # widest window catches the two late ones: precision 8/10, recall among alerted buyers 8/8
    full = [r for r in R["table"] if r["level"] == "project" and r["window"].startswith("full")][0]
    assert (full["hits"], full["recall_buyers_foreseen"]) == (8, 8)
    # buyer-only linkage never does worse than same-project
    assert all(b["hits"] >= p["hits"] for b, p in zip([r for r in R["table"] if r["level"] == "buyer"], [r for r in R["table"] if r["level"] == "project"]))
    assert any("false negatives" in g for g in R["guidance"])


def test_wilson_and_percentile():
    lo, hi = S.wilson(0, 10); assert lo == 0 or lo < 1e-9; assert 0.25 < hi < 0.31
    assert S.pct([1, 2, 3, 4, 5], 0.5) == 3 and S.pct([0, 10], 0.1) == 1


def test_frozen_file_written_before_scoring_and_score_needs_it(tmp_path):
    L = lab()
    with pytest.raises(S.Refusal, match="NOT FROZEN"):
        L.score(out_dir=str(tmp_path))                   # no freeze yet: the test split is never touched
    fz, how = L.freeze(out_dir=str(tmp_path))
    path = tmp_path / "signal_lab_synthetic_frozen.json"
    doc = json.loads(path.read_text()); assert doc["hash"] == fz["hash"] and doc["test_split_touched_before_freeze"] is False
    assert doc["fit"]["lo"] == fz["fit"]["lo"]
    path.unlink()
    with pytest.raises(S.Refusal, match="NOT FROZEN"):
        L.score(out_dir=str(tmp_path))                   # frozen file deleted: refuse


def test_leakage_guard_overlapping_splits():
    sp = spec(); sp["split"] = dict(train=dict(first=None, last="2020-03-01"), test=dict(first="2020-01-01", last="auto"))
    with pytest.raises(S.Refusal, match="LEAKAGE"):
        lab(sp=sp)


def test_fit_ignores_test_split(tmp_path):
    base = lab(); fz0, _ = base.freeze(out_dir=str(tmp_path / "a"))
    # change the TEST triggers (drop them, or move the follow-ons): the fitted window must not move
    n = [x for x in dataset() if not (x["tender_id"].startswith(("t", "f")) and x["d"].year == 2020)]
    fz1, _ = lab(n).freeze(out_dir=str(tmp_path / "b"))
    assert (fz0["fit"]["lo"], fz0["fit"]["hi"]) == (fz1["fit"]["lo"], fz1["fit"]["hi"])
    assert fz0["fit"]["n_train_alerts"] == fz1["fit"]["n_train_alerts"] == 12
    # strict as-of mode: follow-ons published after the train end are ignored in the fit too
    sp = spec(); sp["window"]["strict_asof"] = True
    a = lab(sp=copy.deepcopy(sp)).fit()
    n2 = [dict(x, d=x["d"] + dt.timedelta(days=0)) for x in dataset()]
    for x in n2:
        if x["tender_id"].startswith("f") and x["d"] > D(2019, 12, 31):
            x["d"] = x["d"] + dt.timedelta(days=5)      # perturb only post-train outcomes
    b = lab(n2, copy.deepcopy(sp)).fit()
    assert (a["lo"], a["hi"], a["train_followed"]) == (b["lo"], b["hi"], b["train_followed"])


def test_changed_spec_after_freeze_is_refused(tmp_path):
    lab().freeze(out_dir=str(tmp_path))
    sp = spec(); sp["window"]["quantiles"] = [0.25, 0.75]
    with pytest.raises(S.Refusal, match="FROZEN FILE MISMATCH"):
        lab(sp=sp).freeze(out_dir=str(tmp_path))
    fz, how = lab(sp=sp).freeze(refreeze=True, out_dir=str(tmp_path))          # explicit re-registration is kept on record
    assert len(fz["superseded"]) == 1 and "re-frozen" in how


def test_closed_window_refusal():
    sp = spec(); sp["split"]["test"]["last"] = "2022-12-01"          # dataset ends 2023-01-01, cap 400 d -> windows close by 2021-11-27
    with pytest.raises(S.Refusal, match="OPEN WINDOWS"):
        lab(sp=sp)
    L = lab(); assert L.test_last == D(2023, 1, 1) - dt.timedelta(days=CAP)    # auto = last closed anchor
    # a 2022 trigger exists but is never scored: its window is still open
    n = dataset() + project(900, D(2022, 6, 1), 300)
    L = lab(n)
    assert all(a["anchor"] <= L.test_last for a in L.split_alerts("test"))
    assert any(a["tid"] == "t900" for a in L.alerts) and not any(a["tid"] == "t900" for a in L.split_alerts("test"))


def test_too_little_training_data_refuses():
    sp = spec(); sp["window"]["min_train_followed"] = 50
    with pytest.raises(S.Refusal, match="TOO LITTLE TRAINING DATA"):
        lab(sp=sp).fit()


def test_cli_end_to_end_on_parquet(tmp_path):
    duckdb = pytest.importorskip("duckdb"); pd = pytest.importorskip("pandas")
    rows = [dict(tender_id=n["tender_id"], notice_ref=n["tender_id"], notice_type=n["notice_type"], published_at=pd.Timestamp(n["d"], tz="UTC"),
                 country=n["country"], title=n["title"], description="", buyer_name=n["buyer_name"], buyer_id=None, cpv_codes=n["cpv_codes"],
                 ted_fields=None) for n in dataset()]
    con = duckdb.connect(); con.register("df", pd.DataFrame(rows))
    pq = tmp_path / "notices.parquet"
    con.execute(f"copy (select *, null::struct(lot_ref varchar, title varchar, description varchar, cpv_codes varchar[], \"value\" double, "
                f"currency varchar, contract_start date, contract_end date, contract_duration_days bigint)[] as lots from df) to '{pq}' (format parquet)")
    yml = tmp_path / "s.yaml"
    yml.write_text("""
id: synthetic_cli
trigger: {notice_types: [competition], cpv_prefixes: ["45"], cpv_scope: notice}
follow_on: {notice_types: [competition], cpv_prefixes: ["39"], exclude_cpv_prefixes: ["45"], cpv_scope: notice}
horizon_cap_days: 400
window: {mode: fitted, quantiles: [0.1, 0.9]}
split: {train: {last: 2019-12-31}, test: {first: 2020-01-01}}
""")
    out = tmp_path / "out"
    assert S.main([str(yml), "--dataset", str(pq), "--out-dir", str(out)]) == 0
    assert (out / "signal_lab_synthetic_cli_frozen.json").exists() and (out / "signal_lab_synthetic_cli.md").exists()
    R = json.loads((out / "signal_lab_synthetic_cli.json").read_text())
    assert (R["primary"]["hits"], R["primary"]["n_alerts"]) == (6, 10)
    bad = tmp_path / "bad.yaml"; bad.write_text(yml.read_text().replace("test: {first: 2020-01-01}", "test: {first: 2020-01-01, last: 2022-12-01}"))
    assert S.main([str(bad), "--dataset", str(pq), "--out-dir", str(tmp_path / "out2")]) == 2     # open windows -> refused

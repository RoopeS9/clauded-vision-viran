#!/usr/bin/env python3
"""Signal lab: a signal idea written as YAML -> a pre-registered backtest on the Viran notices dataset.

    python signal_lab.py signals/<id>.yaml --dataset <notices.parquet>

Order of play (the discipline is in the code, not in a promise):
  1. Read the spec. Refuse it if the train/test periods overlap or the test period has windows that are still open.
  2. Build alerts from the TRAIN split only and fit the window (or take the fixed window from the spec).
  3. Write analysis/results/signal_lab_<id>_frozen.json (spec + fitted window + sha256 of both). Nothing from the test
     split has been looked at yet: `Lab.score()` raises if the frozen file is missing or does not match a fresh fit.
  4. Score the TEST split against the frozen window, with placebos, Wilson CIs and a tuning table.

Matching is matcher v3 (analysis/st01_lib.py, analysis/q14.py): buyer = same business ID or same full normalised name
(union-find over both); project = title-token rule (>=3 shared 6-char stems, or >=2 incl. a distinctive stem, or one
distinctive stem). It is re-implemented here so the lab runs on any parquet (the st01_lib module reads
data/notices.parquet from the cwd); `SIGNAL_LAB.md` records the parity check against heldout_st01.
"""
import argparse, collections, datetime as dt, hashlib, json, math, os, random, re, statistics, sys, unicodedata

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "analysis", "results")
DEFAULT_DATASET = "/home/user/data/win-before-the-tender-drops/data/notices.parquet"
LAB_VERSION = "1.0"
SEED = 20261128
STAT_TYPES = ("prior_info", "competition", "award")   # groups used for the "distinctive stem" statistics (as q11)


class Refusal(Exception):
    """The lab refuses to run (leakage, open windows, too little training data)."""


# ----------------------------------------------------------------------------- small stats helpers
def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def pct(v, p):
    v = sorted(v); k = (len(v) - 1) * p; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def boot_median(v, rng, B=2000):
    if len(v) < 2:
        return None
    out = sorted(statistics.median([v[rng.randrange(len(v))] for _ in v]) for _ in range(B))
    return [out[int(.025 * B)], out[int(.975 * B)]]


def months(d):
    return None if d is None else round(d / 30.4375, 1)


def fmt_pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def fmt_ci(ci):
    return "n/a" if not ci or ci[0] is None else f"{100 * ci[0]:.0f}-{100 * ci[1]:.0f}%"


# ----------------------------------------------------------------------------- spec
def _date(x):
    if x is None or isinstance(x, dt.date):
        return x
    return dt.date.fromisoformat(str(x))


def load_spec(path):
    raw = yaml.safe_load(open(path))
    if not isinstance(raw, dict) or "id" not in raw:
        raise Refusal(f"{path}: spec needs at least an `id`, `trigger`, `follow_on`.")
    t = dict(notice_types=list(STAT_TYPES), cpv_prefixes=[], exclude_cpv_prefixes=[], title_regex=None,
             title_regex_or_cpv_prefixes=[], title_exclude_regex=None, work_type=None, first_per_buyer=False,
             anchor="notice_date", include_max_renewals=False, cpv_scope="notice_and_lots")
    t.update(raw.get("trigger") or {})
    f = dict(notice_types=list(STAT_TYPES), cpv_prefixes=[], match_exclude_code_prefixes=[], exclude_cpv_prefixes=[],
             cpv_scope="notice_and_lots")
    f.update(raw.get("follow_on") or {})
    lk = dict(buyer="matcher_v3", same_cpv_division=False, project="title_tokens", primary="project")
    lk.update(raw.get("linkage") or {})
    if lk["project"] in (None, False, "none"):
        lk["project"] = "none"; lk["primary"] = "buyer"
    h = dict(min_lag_days=20, max_lag_days=raw.get("horizon_cap_days", 1100))
    h.update(raw.get("horizon") or {})
    w = dict(mode="fitted", quantiles=[0.10, 0.90], min_train_followed=10)
    w.update(raw.get("window") or {})
    sp = raw.get("split") or {}
    tr = sp.get("train"); te = sp.get("test") or {}
    spec = dict(id=str(raw["id"]), name=raw.get("name", raw["id"]), hypothesis=raw.get("hypothesis", ""),
                registry_status=raw.get("registry_status", "hypothesis"),
                trigger=t, follow_on=f, linkage=lk, horizon=h, window=w, observable_from=str(raw["observable_from"]) if raw.get("observable_from") else None,
                split=dict(train=None if not tr else dict(first=str(_date(tr.get("first"))) if tr.get("first") else None, last=str(_date(tr["last"]))),
                           test=dict(first=str(_date(te["first"])) if te.get("first") else None,
                                     last="auto" if te.get("last", "auto") in (None, "auto") else str(_date(te["last"])))),
                renewals_diagnostic=bool(raw.get("renewals_diagnostic", False)))
    if t["anchor"] not in ("notice_date", "contract_end"):
        raise Refusal("trigger.anchor must be notice_date or contract_end")
    if w["mode"] == "fitted" and not spec["split"]["train"]:
        raise Refusal("window.mode=fitted needs a split.train; otherwise use mode: fixed with lo_days/hi_days.")
    if w["mode"] == "fixed" and ("lo_days" not in w or "hi_days" not in w):
        raise Refusal("window.mode=fixed needs lo_days and hi_days.")
    if not spec["split"]["test"]["first"]:
        raise Refusal("split.test.first is required.")
    return spec


def spec_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


# ----------------------------------------------------------------------------- corpus (matcher v3)
NEW = r"neubau|neue[nrs]? |new build|new (school|hospital|building)|nueva construcci|nuevo |nueva |construcción de (un|una)|nova construç|novo edif|nouveau|nouvelle construction|construction d.une? |uudisrakenn|uusi |uuden |nybygg|nytt |nye |ny skole|nieuwbouw|nuova |realizzazione|budowa|výstavba|novostavb|új "
EXT = r"erweiterung|anbau|extension|ampliaci|ampliaç|agrandissement|laajennu|lisärakenn|tillbyggnad|utbygging|påbygg|uitbreiding|ampliamento|rozbudow|přístavb|nástavb|bővítés"
REN = r"sanierung|renovier|umbau|modernisier|instandsetz|renovation|refurbish|retrofit|rehabilit|reabilita|requalifica|reforma|rénovation|réhabilitation|restructuration|réaménagement|peruskorja|korjaus|saneeraus|perusparann|ombyggnad|renovering|rehabilitering|oppussing|renovatie|verbouw|ristrutturazion|riqualificazion|adeguamento|remont|moderniz|przebudow|rekonstrukc|felújítás|korszerűsítés|uusiminen|utbyte"


def worktype(txt, cpvs):
    """q11 classifier: extension > renovation > new build > unclear."""
    if re.search(EXT, txt):
        return "extension"
    if re.search(REN, txt) or any(x.startswith(("45453", "45454")) for x in cpvs):
        return "renovation"
    if re.search(NEW, txt):
        return "new build"
    return "unclear"


def stems(t):
    return {w[:6] for w in re.findall(r"[a-zäöåüéèøæßçãõáíóúñ]{5,}", t)}


def _norm(s):
    return re.sub(r"[^a-z ]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).split()


PLACEHOLDER_ID = re.compile(r"^(ORG\d+|COM|PUBL|EP|NA|NONE|NULL|TBD|0+)$")


def norm_id(i, cc=None):
    if not i:
        return None
    s = re.sub(r"[\s\-./]", "", i.upper())
    s = re.sub(r"^[A-Z]{2}(?=\d)", "", s)
    if len(s) < 5 or PLACEHOLDER_ID.match(s) or not re.search(r"\d", s):
        return None
    return (cc or "") + ":" + s


def norm_name(n):
    return " ".join(_norm(n or ""))


def title_rule(st, ds, other):
    sh = st & other
    return len(sh) >= 3 or (len(sh) >= 2 and bool(sh & ds)) or (len(sh & ds) >= 1 and max(len(w) for w in sh & ds) >= 6)


def has_prefix(cpvs, prefixes, excl=()):
    return any(c.startswith(tuple(prefixes)) and not (excl and c.startswith(tuple(excl))) for c in cpvs)


class Corpus:
    """Notices -> tender groups, buyer identity (union-find), title statistics. Pure python over ~30k rows."""

    NOTICE_COLS = "tender_id, notice_type, published_at::date as d, country, title, left(description, 800) as descr, buyer_name, buyer_id, cpv_codes, lots, ted_fields"

    def __init__(self, notices):
        self.notices = [n for n in notices if n["d"] is not None]
        self.end = max(n["d"] for n in self.notices)
        self._uf = {}
        for n in self.notices:   # buyer identity over ALL notices, as q14
            nn = norm_name(n["buyer_name"]); ii = norm_id(n["buyer_id"], n["country"])
            if nn: self._find("n:" + nn)
            if ii: self._find("i:" + ii)
            if nn and ii: self._union("n:" + nn, "i:" + ii)
        self.by_tid = collections.defaultdict(list)
        for n in self.notices:
            self.by_tid[n["tender_id"]].append(n)
        # distinctive-stem statistics over the stat groups (as q11: groups with a cpv and a date)
        titles = []
        for tid, ns in self.by_tid.items():
            ns2 = [n for n in ns if n["notice_type"] in STAT_TYPES and n["cpv_codes"]]
            if ns2:
                titles.append(" ".join(sorted({(n["title"] or "").lower() for n in ns2})))
        self.N = len(titles); df = collections.Counter()
        for t in titles:
            df.update(stems(t))
        self.df = df
        self._cache = {}

    @classmethod
    def from_parquet(cls, path):
        import duckdb
        rows = duckdb.connect().execute(f"select {cls.NOTICE_COLS} from '{path}'").fetchall()
        keys = ["tender_id", "notice_type", "d", "country", "title", "descr", "buyer_name", "buyer_id", "cpv_codes", "lots", "ted_fields"]
        return cls([dict(zip(keys, r)) for r in rows])

    def _find(self, x):
        u = self._uf; u.setdefault(x, x)
        while u[x] != x:
            u[x] = u[u[x]]; x = u[x]
        return x

    def _union(self, a, b):
        self._uf[self._find(a)] = self._find(b)

    def bkey(self, name, bid, cc):
        nn = norm_name(name or "")
        if nn:
            return self._find("n:" + nn)
        ii = norm_id(bid, cc)
        return self._find("i:" + ii) if ii else ""

    def distinct(self, st):
        return {w for w in st if self.df[w] / max(self.N, 1) < 0.003}

    def groups(self, types, cpv_scope):
        """One record per tender_id, over notices of `types`: first date, union of cpvs, distinct titles."""
        ck = (tuple(sorted(types)), cpv_scope)
        if ck in self._cache:
            return self._cache[ck]
        out = []
        for tid, ns in self.by_tid.items():
            ns = sorted([n for n in ns if n["notice_type"] in types and n["cpv_codes"] is not None], key=lambda n: n["d"])
            if not ns:
                continue
            cpvs = set()
            for n in ns:
                cpvs |= {c for c in (n["cpv_codes"] or []) if c}
                if cpv_scope == "notice_and_lots":
                    for l in (n["lots"] or []):
                        cpvs |= {c for c in (l.get("cpv_codes") or []) if c}
            ttl = " ".join(sorted({(n["title"] or "").lower() for n in ns}))
            txt = " ".join(sorted({((n["title"] or "") + " " + (n["descr"] or "")).lower() for n in ns}))
            n0 = ns[0]
            out.append(dict(tid=tid, cc=n0["country"], d=ns[0]["d"], bk=self.bkey(n0["buyer_name"], n0["buyer_id"], n0["country"]),
                            buyer=(n0["buyer_name"] or ""), ttl=ttl, txt=txt, cpvs=sorted(cpvs), notices=ns))
        self._cache[ck] = out
        return out


# ----------------------------------------------------------------------------- alerts and follow-ons
def build_followons(corpus, spec):
    f = spec["follow_on"]; out = []
    for g in corpus.groups(f["notice_types"], f["cpv_scope"]):
        c = g["cpvs"]
        if f["cpv_prefixes"] and not has_prefix(c, f["cpv_prefixes"], f["match_exclude_code_prefixes"]):
            continue
        if f["exclude_cpv_prefixes"] and has_prefix(c, f["exclude_cpv_prefixes"]):
            continue
        st = stems(g["ttl"])
        out.append(dict(tid=g["tid"], d=g["d"], bk=g["bk"], st=st, divs={x[:2] for x in c}, ttl=g["ttl"], buyer=g["buyer"]))
    return out


def _lot_end(l):
    if l.get("contract_end"):
        return l["contract_end"]
    if l.get("contract_start") and l.get("contract_duration_days"):
        return l["contract_start"] + dt.timedelta(days=int(l["contract_duration_days"]))
    return None


def _renewals(notice, i, nlots):
    try:
        rm = json.loads(notice["ted_fields"]).get("renewal_max") if notice["ted_fields"] else None
    except Exception:
        rm = None
    if not rm:
        return None
    try:
        v = [int(x) for x in rm]
    except Exception:
        return None
    return v[i] if len(v) == nlots and i < len(v) else max(v)


def build_alerts(corpus, spec):
    t = spec["trigger"]; alerts = []
    tre = re.compile(t["title_regex"], re.I) if t["title_regex"] else None
    xre = re.compile(t["title_exclude_regex"], re.I) if t["title_exclude_regex"] else None
    if t["anchor"] == "contract_end":
        for g in corpus.groups(t["notice_types"], t["cpv_scope"]):
            seen = {}
            for n in g["notices"]:
                lots = n["lots"] or []
                for i, l in enumerate(lots):
                    e = _lot_end(l)
                    if e is None:
                        continue
                    lc = {c for c in (l.get("cpv_codes") or []) if c} or {c for c in (n["cpv_codes"] or []) if c}
                    if t["cpv_prefixes"] and not has_prefix(lc, t["cpv_prefixes"]):
                        continue
                    rm = _renewals(n, i, len(lots)) or 0
                    s = l.get("contract_start")
                    dur = (e - s).days + 1 if s else (l.get("contract_duration_days") or 0)
                    emax = e + dt.timedelta(days=rm * dur) if rm and dur else e
                    a = seen.setdefault(e, dict(divs=set(), pub=n["d"], renew=0, emax=e))
                    a["divs"] |= {c[:2] for c in lc}; a["pub"] = min(a["pub"], n["d"]); a["renew"] = max(a["renew"], rm); a["emax"] = max(a["emax"], emax)
            for e, a in seen.items():
                alerts.append(dict(tid=g["tid"], bk=g["bk"], pub=a["pub"], anchor=e, anchor_max=a["emax"], renewals=a["renew"], cc=g["cc"],
                                   ttl=g["ttl"], buyer=g["buyer"], divs=a["divs"], wt=None))
        return alerts
    for g in corpus.groups(t["notice_types"], t["cpv_scope"]):
        c = g["cpvs"]
        if t["cpv_prefixes"] and not has_prefix(c, t["cpv_prefixes"]):
            continue
        if t["exclude_cpv_prefixes"] and has_prefix(c, t["exclude_cpv_prefixes"]):
            continue
        if tre and not (tre.search(g["ttl"]) or (t["title_regex_or_cpv_prefixes"] and has_prefix(c, t["title_regex_or_cpv_prefixes"]))):
            continue
        if xre and xre.search(g["ttl"]):
            continue
        wt = worktype(g["txt"], c)
        if t["work_type"] and wt not in t["work_type"]:
            continue
        if not g["bk"]:
            continue
        alerts.append(dict(tid=g["tid"], bk=g["bk"], pub=g["d"], anchor=g["d"], anchor_max=g["d"], renewals=0, cc=g["cc"], ttl=g["ttl"],
                           buyer=g["buyer"], divs={x[:2] for x in c}, wt=wt))
    if t["first_per_buyer"]:
        first = {}
        for a in sorted(alerts, key=lambda a: (a["pub"], str(a["tid"]))):
            first.setdefault(a["bk"], a)
        alerts = list(first.values())
    return alerts


class Index:
    """Per-alert candidate follow-ons at two linkage levels (buyer / project)."""

    def __init__(self, corpus, spec, follows):
        self.c = corpus; self.spec = spec
        self.by_bk = collections.defaultdict(list)
        for f in follows:
            self.by_bk[f["bk"]].append(f)
        for v in self.by_bk.values():
            v.sort(key=lambda f: f["d"])
        self.follows = follows
        self.h = spec["horizon"]

    def link(self, a, f, level, ds=None, st=None, anchor=None):
        """Does follow-on f count for alert a at this linkage level? Returns the lag from the anchor or None."""
        lk = self.spec["linkage"]; anchor = anchor or a["anchor"]
        lag = (f["d"] - anchor).days
        if not (self.h["min_lag_days"] <= lag <= self.h["max_lag_days"]) or f["d"] <= a["pub"] or f["tid"] == a["tid"]:
            return None
        if lk["same_cpv_division"] and not (a["divs"] & f["divs"]):
            return None
        if level == "project":
            if st is None:
                st = stems(a["ttl"]); ds = self.c.distinct(st)
            if not title_rule(st, ds, f["st"]):
                return None
        return lag

    def matches(self, a, level, anchor=None, bk=None):
        st = ds = None
        if level == "project":
            st = stems(a["ttl"]); ds = self.c.distinct(st)
        out = []
        for f in self.by_bk.get(a["bk"] if bk is None else bk, []):
            lag = self.link(a, f, level, ds, st, anchor)
            if lag is not None:
                out.append((lag, f["d"], f["tid"]))
        return sorted(out)


# ----------------------------------------------------------------------------- the lab
class Lab:
    def __init__(self, spec, corpus):
        self.spec = spec; self.c = corpus
        self.end = corpus.end
        h = spec["horizon"]; self.minlag, self.cap = h["min_lag_days"], h["max_lag_days"]
        self.sp = spec["split"]
        self.train_last = _date(self.sp["train"]["last"]) if self.sp["train"] else None
        self.train_first = _date(self.sp["train"]["first"]) if self.sp["train"] and self.sp["train"]["first"] else None
        self.test_first = _date(self.sp["test"]["first"])
        self.obs_from = _date(spec["observable_from"])
        self.rng = random.Random(SEED)
        self.alerts = build_alerts(corpus, spec)
        self.follows = build_followons(corpus, spec)
        self.idx = Index(corpus, spec, self.follows)
        self.level = spec["linkage"]["primary"]
        self.levels = ["buyer"] + (["project"] if spec["linkage"]["project"] != "none" else [])
        self._check_split()

    # -- guards ---------------------------------------------------------------------------------------------
    def closed_last(self):
        """Last anchor date whose horizon has fully closed by the dataset end."""
        return self.end - dt.timedelta(days=self.cap)

    def _check_split(self):
        s = self.sp["test"]["last"]
        self.test_last = self.closed_last() if s == "auto" else _date(s)
        if self.train_last and self.train_last >= self.test_first:
            raise Refusal(f"LEAKAGE GUARD: train ends {self.train_last} but test starts {self.test_first}; the splits overlap.")
        if self.test_last > self.closed_last():
            raise Refusal(f"OPEN WINDOWS: test period runs to {self.test_last}, but windows only close by {self.closed_last()} "
                          f"(dataset end {self.end} minus horizon cap {self.cap} days). Shorten the test period or the cap; "
                          f"scoring open windows would count not-yet-happened follow-ons as misses.")
        if self.test_last < self.test_first:
            raise Refusal(f"EMPTY TEST PERIOD: {self.test_first}..{self.test_last} (dataset ends {self.end}, cap {self.cap} d).")

    def split_alerts(self, which):
        if which == "train":
            if not self.train_last:
                return []
            return [a for a in self.alerts if (self.train_first is None or a["anchor"] >= self.train_first) and a["anchor"] <= self.train_last]
        return [a for a in self.alerts if self.test_first <= a["anchor"] <= self.test_last]

    def eligibility(self, a, lo=None, hi=None):
        """Returns None if scoreable, else a reason (the status table in the report)."""
        if lo is not None and self.obs_from and a["anchor"] + dt.timedelta(days=lo) < self.obs_from:
            return "left-censored (window opens before the dataset covers this source)"
        if a["pub"] > a["anchor"] + dt.timedelta(days=hi if hi is not None else self.cap):
            return "alert published after its window closed"
        return None

    # -- training: fit -----------------------------------------------------------------------------------------
    def fit(self):
        w = self.spec["window"]; train = self.split_alerts("train")
        out = dict(mode=w["mode"], n_train_alerts=len(train))
        if w["mode"] == "fixed":
            lo, hi = float(w["lo_days"]), float(w["hi_days"])
            out.update(lo=lo, hi=hi, source="fixed in spec (a pre-registered prior, not fitted on data)",
                       iqr=None, p1090=None, stated_likelihood=None, train_followed=0)
            return out
        strict = bool(w.get("strict_asof", False))
        firsts = []; per = []
        for a in train:
            m = self.idx.matches(a, self.level)
            if strict:
                m = [x for x in m if x[1] <= self.train_last]
            per.append(m)
            if m:
                firsts.append(m[0][0])
        if len(firsts) < w["min_train_followed"]:
            raise Refusal(f"TOO LITTLE TRAINING DATA: {len(firsts)} followed train alerts (of {len(train)}); need >= {w['min_train_followed']} "
                          f"to fit a window. Use window.mode: fixed with a stated prior, or widen the train split.")
        q = {k: pct(firsts, p) for k, p in dict(p10=.10, p25=.25, median=.5, p75=.75, p90=.90).items()}
        qlo, qhi = w["quantiles"]
        lo, hi = pct(firsts, qlo), pct(firsts, qhi)
        in_win = sum(1 for m in per if any(lo <= x[0] <= hi for x in m))
        out.update(lo=lo, hi=hi, source=f"fitted p{int(qlo * 100)}..p{int(qhi * 100)} of the first matched lag on train alerts",
                   quantiles=q, train_followed=len(firsts), followed_rate=len(firsts) / len(train),
                   stated_likelihood=in_win / len(train), stated_likelihood_k=in_win,
                   iqr=[q["p25"], q["p75"]], p1090=[q["p10"], q["p90"]], strict_asof=strict)
        return out

    def freeze(self, refreeze=False, out_dir=RES):
        fit = self.fit()
        body = dict(lab_version=LAB_VERSION, spec=self.spec, spec_hash=spec_hash(self.spec),
                    dataset=dict(end=str(self.end), n_notices=len(self.c.notices)),
                    split_resolved=dict(train=self.sp["train"], test_first=str(self.test_first), test_last=str(self.test_last),
                                        closed_last=str(self.closed_last())), fit=fit)
        h = spec_hash(body)
        path = os.path.join(out_dir, f"signal_lab_{self.spec['id']}_frozen.json")
        os.makedirs(out_dir, exist_ok=True)
        prev = None
        if os.path.exists(path):
            prev = json.load(open(path))
            if prev.get("hash") == h:
                self.frozen = prev; return prev, "verified (identical to the existing frozen file)"
            if not refreeze:
                raise Refusal(f"FROZEN FILE MISMATCH: {path} (hash {prev.get('hash', '')[:12]}) differs from the spec/fit now "
                              f"(hash {h[:12]}). The spec or dataset changed after freezing. Re-freezing after seeing test results "
                              f"defeats the pre-registration; if you really mean a new pre-registration, pass --refreeze (the old hash is kept in the file).")
        doc = dict(body, hash=h, frozen_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   test_split_touched_before_freeze=False, superseded=(prev.get("superseded", []) + [prev["hash"]]) if prev else [])
        json.dump(doc, open(path, "w"), indent=1, default=str)
        self.frozen = doc
        return doc, "written" if not prev else "re-frozen (previous hash recorded under `superseded`)"

    # -- scoring ------------------------------------------------------------------------------------------------
    def score(self, out_dir=RES, with_table=True):
        fz = getattr(self, "frozen", None)
        if fz is None:
            raise Refusal("NOT FROZEN: call freeze() (writes the frozen file) before score(); the test split is not touched until then.")
        path = os.path.join(out_dir, f"signal_lab_{self.spec['id']}_frozen.json")
        if not os.path.exists(path) or json.load(open(path)).get("hash") != fz["hash"]:
            raise Refusal("NOT FROZEN: the frozen file on disk is missing or does not match this run.")
        fit = fz["fit"]; lo, hi = fit["lo"], fit["hi"]
        test = self.split_alerts("test")
        status = collections.Counter(); scored = []
        for a in test:
            why = self.eligibility(a, lo, hi)
            if why:
                status[why] += 1
            else:
                scored.append(a)
        R = dict(id=self.spec["id"], hash=fz["hash"], window=[lo, hi], n_test_candidates=len(test), n_scored=len(scored),
                 status=dict(status), primary_level=self.level)
        R["primary"] = self.eval_window(scored, lo, hi, self.level, test)
        a_all = self.alerts
        R["coverage_of_alerts"] = dict(
            total_alerts=len(a_all),
            before_test_period=sum(1 for a in a_all if a["anchor"] < self.test_first),
            test_period=len(test), scored=len(scored),
            right_censored_window_still_open=sum(1 for a in a_all if a["anchor"] > self.test_last),
            right_censored_by_year=dict(sorted(collections.Counter(a["anchor"].year for a in a_all if a["anchor"] > self.test_last).items())))
        R["levels"] = {}
        if with_table:
            wins = {}
            if fit["mode"] == "fitted":
                wins["IQR (p25..p75)"] = tuple(fit["iqr"]); wins["p10..p90"] = tuple(fit["p1090"])
            else:
                mid = (lo + hi) / 2; q = (hi - lo) / 4
                wins["frozen window, middle half"] = (mid - q, mid + q); wins["frozen window"] = (lo, hi)
            wins[f"full horizon ({self.minlag}..{self.cap})"] = (float(self.minlag), float(self.cap))
            rows = []
            for lv in self.levels:
                for nm, (a_, b_) in wins.items():
                    r = self.eval_window(scored, a_, b_, lv, test)
                    rows.append(dict(level=lv, window=nm, lo=a_, hi=b_, **r))
            R["table"] = rows
            R["guidance"] = self.guidance(rows, (lo, hi), fit)
        if self.spec["renewals_diagnostic"]:
            R["renewals_diagnostic"] = self.renewals_diag(scored, lo, hi)
        return R

    def renewals_diag(self, scored, lo, hi):
        sub = [a for a in scored if a["renewals"] and a["anchor_max"] != a["anchor"]]
        res = dict(n_with_renewals=len(sub), n_scored=len(scored))
        if not sub:
            return res
        for nm, key in (("base_end", "anchor"), ("end_with_max_renewals", "anchor_max")):
            h = 0
            for a in sub:
                m = self.idx.matches(a, self.level, anchor=a[key])
                h += 1 if any(lo <= x[0] <= hi for x in m) else 0
            res[nm] = dict(k=h, n=len(sub), rate=h / len(sub), wilson=wilson(h, len(sub)))
        return res

    def eval_window(self, scored, lo, hi, level, test_all):
        rng = random.Random(SEED); n = len(scored); W = hi - lo
        L = [self.idx.matches(a, level) for a in scored]
        hit_any = [any(lo <= x[0] <= hi for x in m) for m in L]
        first = [bool(m) and lo <= m[0][0] <= hi for m in L]
        lead = []; lag = []
        for a, m, h in zip(scored, L, hit_any):
            if h:
                x = next(x for x in m if lo <= x[0] <= hi)
                lead.append((x[1] - a["pub"]).days); lag.append(x[0])
        k = sum(hit_any)
        # recall: follow-on tenders in the period reachable from test alerts, foreseen by a scored alert at this level
        d0 = self.test_first + dt.timedelta(days=self.minlag); d1 = self.test_last + dt.timedelta(days=self.cap)
        if self.obs_from:
            d0 = max(d0, self.obs_from)
        d1 = min(d1, self.end)
        in_period = [f for f in self.follows if d0 <= f["d"] <= d1]       # same universe for every window and linkage
        universe = {f["tid"] for f in in_period}
        abuyers = {a["bk"] for a in scored}
        universe_b = {f["tid"] for f in in_period if f["bk"] in abuyers}   # follow-ons of buyers that raised an alert
        foreseen = set()
        for a, m in zip(scored, L):
            foreseen |= {x[2] for x in m if lo <= x[0] <= hi}
        foreseen_b = foreseen & universe_b; foreseen &= universe
        # placebo 1: same-width window at a random offset inside the horizon (same linkage, same alerts)
        T = 300; pl = []
        for m in L:
            lags = [x[0] for x in m]; h = 0
            for _ in range(T):
                s = rng.uniform(self.minlag, max(self.minlag, self.cap - W))
                h += 1 if any(s <= v <= s + W for v in lags) else 0
            pl.append(h / T)
        # placebo 2: shuffled buyer: this alert against the follow-ons of a random other buyer, real window
        keys = list(self.idx.by_bk.keys()); T2 = 100; sh = []
        for a in scored:
            st = stems(a["ttl"]); ds = self.c.distinct(st) if level == "project" else None; h = 0
            for _ in range(T2):
                bk = rng.choice(keys)
                if bk == a["bk"]:
                    continue
                ok = False
                for f in self.idx.by_bk[bk]:
                    lg = self.idx.link(a, f, level, ds, st if level == "project" else None)
                    if lg is not None and lo <= lg <= hi:
                        ok = True; break
                h += ok
            sh.append(h / T2)
        pm = sum(pl) / n if n else None
        sims = 4000; ge = 0
        for _ in range(sims):
            ge += 1 if sum(1 for q in pl if rng.random() < q) >= k else 0
        return dict(
            n_alerts=n, n_buyers=len({a['bk'] for a in scored}), hits=k, precision=k / n if n else None, precision_wilson=wilson(k, n),
            hits_first_match_only=sum(first),
            median_lead_days=statistics.median(lead) if lead else None, median_lead_ci=boot_median(lead, rng),
            median_lag_from_anchor_days=statistics.median(lag) if lag else None,
            recall_universe=len(universe), recall_foreseen=len(foreseen),
            recall=len(foreseen) / len(universe) if universe else None, recall_wilson=wilson(len(foreseen), len(universe)),
            recall_buyers_universe=len(universe_b), recall_buyers_foreseen=len(foreseen_b),
            recall_buyers=len(foreseen_b) / len(universe_b) if universe_b else None, recall_buyers_wilson=wilson(len(foreseen_b), len(universe_b)),
            placebo_random_offset=pm, placebo_shuffled_buyer=sum(sh) / n if n else None,
            p_vs_placebo=ge / sims if n else None)

    def guidance(self, rows, win, fit):
        lv0 = self.level
        key = lambda lv, lo, hi: next((r for r in rows if r["level"] == lv and abs(r["lo"] - lo) < 1e-6 and abs(r["hi"] - hi) < 1e-6), None)
        base = key(lv0, *win)
        if base is None:
            return ["(primary window not in table)"]
        wide = [r for r in rows if r["level"] == lv0 and (r["hi"] - r["lo"]) > (win[1] - win[0]) + 1e-6]
        narrow = [r for r in rows if r["level"] == lv0 and (r["hi"] - r["lo"]) < (win[1] - win[0]) - 1e-6]
        other_lv = [r for r in rows if r["level"] != lv0 and abs(r["lo"] - win[0]) < 1e-6 and abs(r["hi"] - win[1]) < 1e-6]
        f = lambda x: fmt_pct(x)
        out = []
        pr = lambda r: f"precision {f(base['precision'])} -> {f(r['precision'])}, placebo {f(base['placebo_random_offset'])} -> {f(r['placebo_random_offset'])}"
        fn = []
        if wide:
            r = max(wide, key=lambda r: (r["hi"] - r["lo"]))
            fn.append(f"widen the window to {r['window']} (recall {f(base['recall_buyers'])} -> {f(r['recall_buyers'])}{' - no gain on this data' if (r['recall_buyers'] or 0) <= (base['recall_buyers'] or 0) else ''}; {pr(r)})")
        for r in other_lv:
            if lv0 == "project":
                fn.append(f"loosen linkage from same-project to buyer-only (recall {f(base['recall_buyers'])} -> {f(r['recall_buyers'])}; {pr(r)})")
        if fn:
            out.append("For fewer false negatives (missed follow-on tenders), " + " or ".join(fn) + ". Cost: more alerts that fire without a matching tender, "
                       "and each extra point of precision gained that the placebo also reaches is not real.")
        fp = []
        if narrow:
            r = min(narrow, key=lambda r: (r["hi"] - r["lo"]))
            fp.append(f"narrow the window to {r['window']} (precision {f(base['precision'])} -> {f(r['precision'])}, recall {f(base['recall_buyers'])} -> {f(r['recall_buyers'])})")
        for r in other_lv:
            if lv0 == "buyer":
                fp.append(f"require the same project (title tokens) as well as the same buyer (precision {f(base['precision'])} -> {f(r['precision'])}, recall {f(base['recall_buyers'])} -> {f(r['recall_buyers'])})")
        if fp:
            out.append("For fewer false positives (alerts with no follow-on), " + " or ".join(fp) + ". Cost: recall falls, so more follow-on tenders are missed.")
        if not out:
            out.append("The tuning table has a single row; add linkage levels or windows to see a trade-off.")
        return out


# ----------------------------------------------------------------------------- report
def render_md(spec, fz, R, corpus_end):
    P = R["primary"]; fit = fz["fit"]; lo, hi = fit["lo"], fit["hi"]
    L = []
    a = L.append
    a(f"# Signal lab: {spec['name']} (`{spec['id']}`)")
    a("")
    a(f"Registry status of the idea: **{spec['registry_status']}**. Frozen spec hash `{fz['hash'][:16]}` "
      f"(`signal_lab_{spec['id']}_frozen.json`, written before the test split was scored). Dataset ends {corpus_end}.")
    a("")
    if spec["hypothesis"]:
        a(f"**Hypothesis.** {spec['hypothesis'].strip()}")
        a("")
    sp = fz["split_resolved"]
    a("## Setup")
    a(f"- Alert (trigger): {', '.join(spec['trigger']['notice_types'])} notices, CPV {spec['trigger']['cpv_prefixes'] or 'any'}"
      + (f", title /{spec['trigger']['title_regex']}/" if spec['trigger']['title_regex'] else "")
      + (f", work type {spec['trigger']['work_type']}" if spec['trigger']['work_type'] else "")
      + f"; anchor = {spec['trigger']['anchor']}.")
    a(f"- Follow-on: {', '.join(spec['follow_on']['notice_types'])} notices, CPV {spec['follow_on']['cpv_prefixes'] or 'any'}; linkage = same buyer (matcher v3)"
      + (", same CPV division" if spec['linkage']['same_cpv_division'] else "")
      + ("; strict level adds the title-token project rule." if spec['linkage']['project'] != 'none' else "; no project level."))
    a(f"- Horizon: {spec['horizon']['min_lag_days']}..{spec['horizon']['max_lag_days']} days from the anchor. Primary linkage: **{R['primary_level']}**.")
    tr = sp["train"]
    a(f"- Train: anchors {tr['first'] or 'earliest'}..{tr['last']} (n={fit['n_train_alerts']} alerts)." if tr else "- Train: none (window fixed in the spec).")
    a(f"- Test: anchors {sp['test_first']}..{sp['test_last']} (windows closed by the dataset end; latest closed anchor {sp['closed_last']}).")
    a(f"- **Frozen window: {lo:.0f}..{hi:.0f} days ({months(lo)}..{months(hi)} months) from the anchor** ({fit['source']})."
      + (f" Stated likelihood on train: {fit['stated_likelihood_k']}/{fit['n_train_alerts']} = {fmt_pct(fit['stated_likelihood'])}." if fit.get("stated_likelihood") is not None else ""))
    a("")
    cv = R["coverage_of_alerts"]
    a("## What can be scored")
    a(f"The dataset yields {cv['total_alerts']} alerts in all. {cv['scored']} are scored; {cv['test_period'] - cv['scored']} more are in the test period but excluded (reasons below); "
      f"{cv['before_test_period']} precede the test period (used for fitting, or not at all when the window is fixed); "
      f"**{cv['right_censored_window_still_open']} are right-censored: their windows close after the dataset end ({corpus_end}), so they cannot be scored yet** "
      f"(by anchor year: {', '.join(f'{k}: {v}' for k, v in cv['right_censored_by_year'].items()) or 'none'}).")
    a("")
    a("## Headline (test split, frozen window)")
    a(f"Test candidates {R['n_test_candidates']}; scored {R['n_scored']}." + ("".join(f" Excluded: {v} {k}." for k, v in R["status"].items())))
    a("")
    a("| Metric | Value |"); a("|---|---|")
    a(f"| Alerts (n) | {P['n_alerts']} (from {P['n_buyers']} distinct buyers; alerts of one buyer are not independent) |")
    a(f"| Precision: alerts followed by a matching tender inside the window | **{P['hits']}/{P['n_alerts']} = {fmt_pct(P['precision'])}** (Wilson {fmt_ci(P['precision_wilson'])}) |")
    a(f"| Recall (coverage): all follow-on tenders in the test period that an alert foresaw | {P['recall_foreseen']}/{P['recall_universe']} = {fmt_pct(P['recall'])} (Wilson {fmt_ci(P['recall_wilson'])}) |")
    a(f"| Recall among buyers we alerted: their follow-on tenders that an alert foresaw | {P['recall_buyers_foreseen']}/{P['recall_buyers_universe']} = {fmt_pct(P['recall_buyers'])} (Wilson {fmt_ci(P['recall_buyers_wilson'])}) |")
    if P["median_lead_days"] is not None:
        ci = P["median_lead_ci"]
        a(f"| Median lead time, alert to follow-on tender (hits) | {P['median_lead_days']:.0f} d = {months(P['median_lead_days'])} mo" + (f" (bootstrap {ci[0]:.0f}-{ci[1]:.0f} d)" if ci else "") + " |")
    else:
        a("| Median lead time | no hits |")
    a(f"| Placebo A: same-width window at a random offset | {fmt_pct(P['placebo_random_offset'])} |")
    a(f"| Placebo B: alert paired with a random other buyer | {fmt_pct(P['placebo_shuffled_buyer'])} |")
    a(f"| Simulated p(placebo A >= observed hits) | {P['p_vs_placebo']:.2f} |" if P["p_vs_placebo"] is not None else "| p vs placebo | n/a |")
    a(f"| Variant: first matched follow-on (not any) inside the window | {P['hits_first_match_only']}/{P['n_alerts']} |")
    if fit.get("stated_likelihood") is not None and P["precision"] is not None:
        a(f"| Calibration: stated on train vs observed on test | {fmt_pct(fit['stated_likelihood'])} vs {fmt_pct(P['precision'])} |")
    a("")
    if P["n_alerts"] == 0:
        a("**Verdict: nothing to score (0 scoreable test alerts); see the status counts above.**")
    elif P["n_alerts"] < 10:
        a(f"**Verdict: only {P['n_alerts']} scoreable alerts; too few for a verdict. The numbers are descriptive and the intervals are wide.**")
    else:
        beat = P["precision"] is not None and P["placebo_random_offset"] is not None and P["precision"] > P["placebo_random_offset"] and (P["p_vs_placebo"] if P["p_vs_placebo"] is not None else 1) < 0.05 \
            and P["placebo_shuffled_buyer"] is not None and P["precision"] > 2 * P["placebo_shuffled_buyer"]
        a("**Verdict: " + ("the window beats both placebos (p<0.05)." if beat else
          "the window does NOT clearly beat the placebos (random-offset p>=0.05, or not >2x the shuffled-buyer control). Treat the timing as unproven; the linkage evidence is in placebo B.") + "**")
    a("")
    if "table" in R:
        a("## Tuning table (descriptive, not pre-registered: same test alerts, other knob settings)")
        a("The row marked * is the frozen primary. Precision = alerts with a follow-on in the window; recall = follow-on tenders foreseen; placebo = same-width random-offset window.")
        a("")
        a("| Linkage | Window (days) | Alerts | Precision (Wilson) | Recall, alerted buyers | Recall, all | Median lead | Placebo A | Placebo B |"); a("|---|---|---|---|---|---|---|---|---|")
        for r in R["table"]:
            star = "*" if r["level"] == R["primary_level"] and abs(r["lo"] - lo) < 1e-6 and abs(r["hi"] - hi) < 1e-6 else ""
            ml = f"{r['median_lead_days']:.0f} d" if r["median_lead_days"] is not None else "-"
            a(f"| {'same project' if r['level'] == 'project' else 'buyer only'}{star} | {r['window']} {r['lo']:.0f}..{r['hi']:.0f} | {r['n_alerts']} | "
              f"{r['hits']}/{r['n_alerts']} = {fmt_pct(r['precision'])} ({fmt_ci(r['precision_wilson'])}) | {r['recall_buyers_foreseen']}/{r['recall_buyers_universe']} = {fmt_pct(r['recall_buyers'])} | {r['recall_foreseen']}/{r['recall_universe']} = {fmt_pct(r['recall'])} | {ml} | {fmt_pct(r['placebo_random_offset'])} | {fmt_pct(r['placebo_shuffled_buyer'])} |")
        a("")
        a("Recall is measured on one fixed set of follow-on tenders (all in the test period; and those of the buyers we alerted), so rows are comparable. Placebo B draws the other buyer from buyers that have any follow-on notice, so it is an upper-side control. Windows reaching before the dataset covers the source give a floor for precision.")
        a("")
        a("### What to turn")
        for s in R["guidance"]:
            a(f"- {s}")
        a("")
    if "renewals_diagnostic" in R:
        d = R["renewals_diagnostic"]
        a("## Diagnostic: contract end vs end incl. maximum renewals (exploratory)")
        a(f"{d['n_with_renewals']} of the {d['n_scored']} scored alerts carry a maximum-renewals value that moves the end date." + (
            "" if d["n_with_renewals"] == 0 else " Same frozen window, anchor = " + "; anchor = ".join(
                f"{nm.replace('_', ' ')}: {d[nm]['k']}/{d[nm]['n']} = {fmt_pct(d[nm]['rate'])} (Wilson {fmt_ci(d[nm]['wilson'])})" for nm in ("base_end", "end_with_max_renewals"))))
        a("")
    a("## Reading guide")
    a("- A **false positive** is an alert with no matching tender inside the window; a **false negative** is a follow-on tender that no alert foresaw.")
    a("- Misses count. The window, linkage and split were fixed before scoring; the tuning table only shows what other settings would have done.")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------- CLI
def run(spec_path, dataset, out_dir=RES, refreeze=False, freeze_only=False, corpus=None):
    spec = load_spec(spec_path)
    corpus = corpus or Corpus.from_parquet(dataset)
    lab = Lab(spec, corpus)
    fz, how = lab.freeze(refreeze=refreeze, out_dir=out_dir)
    print(f"[lab] frozen file {how}: hash {fz['hash'][:16]}; window {fz['fit']['lo']:.1f}..{fz['fit']['hi']:.1f} d")
    if freeze_only:
        return fz, None
    R = lab.score(out_dir=out_dir)
    json.dump(R, open(os.path.join(out_dir, f"signal_lab_{spec['id']}.json"), "w"), indent=1, default=str)
    md = render_md(spec, fz, R, corpus.end)
    open(os.path.join(out_dir, f"signal_lab_{spec['id']}.md"), "w").write(md)
    return fz, R


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec"); ap.add_argument("--dataset", default=DEFAULT_DATASET)
    ap.add_argument("--out-dir", default=RES)
    ap.add_argument("--freeze-only", action="store_true", help="fit on train and write the frozen file; do not score")
    ap.add_argument("--refreeze", action="store_true", help="allow replacing a frozen file whose hash no longer matches (old hash is recorded)")
    a = ap.parse_args(argv)
    try:
        fz, R = run(a.spec, a.dataset, a.out_dir, a.refreeze, a.freeze_only)
    except Refusal as e:
        print(f"[lab] REFUSED: {e}", file=sys.stderr); return 2
    if R:
        P = R["primary"]
        print(f"[lab] alerts {P['n_alerts']}  precision {fmt_pct(P['precision'])} ({fmt_ci(P['precision_wilson'])})  recall {fmt_pct(P['recall'])}  "
              f"placebo A {fmt_pct(P['placebo_random_offset'])}  placebo B {fmt_pct(P['placebo_shuffled_buyer'])}")
        print(f"[lab] report: {os.path.join(a.out_dir, 'signal_lab_' + fz['spec']['id'] + '.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

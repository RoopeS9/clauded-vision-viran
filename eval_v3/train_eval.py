#!/usr/bin/env python3
"""Train building units for the v3 rule development (eval_v3/TRAIN.md), built only from forced-train buildings that have a truth
file in eval_v3/truth/train/. Used until eval_v3/units.json carries these buildings; never contains a test unit.

Each unit follows the shared eval_v3 unit format (NIGHT_BRIEF): unit_id, name, aliases, building_type, municipality, owner_ids,
user_ids, primary_buyer_id, completion {date, basis}, prediction_date (= completion - 12 months), split = "train".
construction_notices are found by rules.construction_notices() (CPV 45 notices by the unit's IDs naming an alias), as of the
prediction date. Completion = last day of the stated completion month in cases/heldout/raw/*.json (held-out buildings) or the
case file (Kamppi, Noodi, Ikaalinen). IDs beyond the case file's buyer are the ones verified in r0_log.md / the case notes.
"""
from __future__ import annotations

import calendar
import datetime as dt
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# unit_id: (name, building_type, owner_ids, user_ids, aliases, completion month or date, completion basis)
_UNITS = {
    "ahtari_kampus": ("Ähtärin kampus (Sedu + Ähtäri lukio)", "school", ["1007629-5"], ["0184622-7"], ["ähtärin kampus", "tuomarniemi"], "2025-09", "t4_ahtari_kampus"),
    "astra_abo": ("Astra, Åbo Akademi", "school", ["0246312-1"], [], ["astra"], "2025-09", "t2_astra_abo"),
    "hamina_neuvotonkoulu": ("Neuvottoman koulu ja päiväkoti", "school", ["0242496-6"], [], ["neuvottoma"], "2025-08", "t1_hamina_neuvotonkoulu"),
    "helsinki_kamppi_thk": ("Kampin terveys- ja hyvinvointikeskus", "hospital_health", ["0201256-6"], [], ["kampin terveys", "kampin hyvinvointi"], "2026-09-15", "cases/live/kampin_thk.json: building completed 2026-09-15"),
    "ikaalinen_valkean_ruusun": ("Valkean ruusun koulun laajennus", "school", ["0203797-4"], [], ["valkean ruusun"], "2026-11-30", "cases/ikaalinen_school.json expected_completion"),
    "janakkala_tervakoski": ("Tervakosken koulu- ja monitoimikeskus", "school", ["0147510-4"], [], ["tervakosk"], "2025-07", "t1_janakkala_tervakoski"),
    "karhula_paloasema": ("Karhulan paloasema", "rescue_station", ["3144631-2"], ["3221311-5"], ["karhulan paloasema", "karhulan pelastusasema"], "2025-08", "t4_karhula_paloasema"),
    "kirkkonummi_gesterby": ("Gesterbyn koulukeskus Wigge", "school", ["0203107-0"], [], ["gesterby", "wigge"], "2025-12", "t3_kirkkonummi_gesterby"),
    "kokkola_piispanmaki": ("Piispanmäen koulu ja päiväkoti", "school", ["0179377-8"], [], ["piispanmä"], "2025-10", "t3_kokkola_piispanmaki"),
    "kouvola_inkeroinen": ("Inkeroisten monitoimitalo", "school", ["0161075-9"], [], ["inkeroi"], "2025-08", "t1_kouvola_inkeroinen"),
    "lappeenranta_paakirjasto": ("Lappeenrannan pääkirjasto", "library", ["0162193-3"], [], ["pääkirjasto"], "2025-09", "t4_lappeenranta_paakirjasto"),
    "lempaala_saaksjarvi": ("Sääksjärven koulukeskus, alakoulun laajennus", "school", ["0150783-1"], [], ["sääksjärv", "sääskjärv"], "2025-07", "t1_lempaala_saaksjarvi"),
    "lieto_keskuskoulu": ("Liedon uusi Keskuskoulu", "school", ["0134698-6"], [], ["keskuskoulu", "taatila"], "2026-04", "t1_lieto_keskuskoulu"),
    "liminga_koulukoti": ("Limingan koulukoti, uudisrakennus", "care_home", ["1503388-4"], ["0186550-8"], ["limingan koulukoti", "limingan koulukodin"], "2025-08", "t2_liminga_koulukoti"),
    "loviisa_pelastusasema": ("Loviisan pelastusasema", "rescue_station", ["3221339-3"], [], ["loviisan pelastusasema", "loviisan paloasema", "lovisa räddningsstation"], "2025-09", "t2_loviisa_pelastusasema"),
    "noodi_research_hub": ("Noodi (Research Hub), Hervanta", "school", ["2268637-3"], ["2844561-8"], ["noodi", "research hub"], "2026-08-31", "cases/noodi_research_hub.json expected_completion"),
    "nurmijarvi_lepsama": ("Lepsämän koulu ja päiväkoti (Kaikumetsä)", "school", ["9014643-2"], [], ["lepsämä", "kaikumetsä"], "2025-09", "t3_nurmijarvi_lepsama"),
    "oulu_saari": ("Keskustakirjasto Saari", "library", ["0187690-1"], [], ["pääkirjasto", "keskustakirjasto"], "2025-11", "t2_oulu_saari"),
    "oulu_tuira": ("Tuiran monitoimitalo", "school", ["0187690-1"], [], ["tuiran monitoimitalo", "tuiran koulu"], "2025-08", "t1_oulu_tuira"),
    "oys_f": ("OYS 2030 F-rakennus", "hospital_health", ["3221326-2"], [], ["f-rakennus", "f-rakennuksen"], "2025-06", "t2_oys_f"),
    "pori_itaporin_paivakoti": ("Itä-Porin päiväkoti", "daycare", ["0137323-9"], [], ["itä-porin päiväko", "koivistoi"], "2025-11", "t1_pori_itaporin_paivakoti"),
    "rovaniemi_vaaranlampi": ("Vaaranlammen monitoimitalo", "school", ["1978283-1"], [], ["vaaranlam"], "2025-08", "t1_rovaniemi_vaaranlampi"),
    "siilinjarvi_ahmo": ("Ahmon koulukeskus, vaihe 1", "school", ["0172718-0"], [], ["ahmon"], "2025-12", "t3_siilinjarvi_ahmo"),
    "tampere_lamminpaa": ("Lamminpään koulu, uudisrakennus", "school", ["2863261-6", "0211675-2"], [], ["lamminpää"], "2025-06", "t1_tampere_lamminpaa"),
    "tampere_virastotalo": ("Tampereen kaupungintalo (Virastotalo)", "other", ["2863261-6", "0211675-2"], [], ["virastotalo", "kaupungintalo"], "2026-06", "t2_tampere_virastotalo"),
    "toholampi_paloasema": ("Toholammin paloasema", "rescue_station", ["3221325-4"], [], ["toholammin paloasema", "toholammin pelastusasema"], "2026-06", "t4_toholampi_paloasema"),
    "turku_paihde": ("Päihdehuollon monipalvelukeskus Toivo", "care_home", ["3221065-1"], [], ["päihdehuollon monipalvelukesk", "mäntymä"], "2025-09", "t2_turku_paihde"),
    "tuusula_riihikallio": ("Riihikallion koulu", "school", ["0131661-3"], [], ["riihikallio"], "2025-10", "t3_tuusula_riihikallio"),
    "uusikaupunki_kirjasto": ("Uudenkaupungin pääkirjasto", "library", ["0144036-6"], [], ["pääkirjasto"], "2025-04", "t4_uusikaupunki_kirjasto"),
    "vanha_vaasan_sairaala": ("Vanhan Vaasan sairaala, uudisrakennus", "hospital_health", ["1503388-4"], ["0244688-2"], ["vanhan vaasan sairaala", "vanha vaasan sairaala"], "2025-11", "t4_vanha_vaasan_sairaala"),
    "ylojarvi_kuru": ("Kurun yhtenäiskoulu", "school", ["0158221-7"], [], ["kurun"], "2025-12", "t3_ylojarvi_kuru"),
    "ylojarvi_valo": ("Koulutuskeskus Valo, laajennus", "school", ["2605630-1", "2863261-6"], ["0158221-7", "0211675-2"], ["koulutuskeskus valo", "valon laajennus"], "2026-07", "t1_ylojarvi_valo"),
}


def _completion(s: str) -> dt.date:
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return dt.date.fromisoformat(s)
    y, m = map(int, s.split("-"))
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def minus_year(d: dt.date) -> dt.date:
    return dt.date(d.year - 1, d.month, min(d.day, calendar.monthrange(d.year - 1, d.month)[1]))


def truth_files() -> dict[str, dict]:
    """unit_id -> truth label dict. r0_<slug> supersedes known_<slug> for the same building."""
    out = {}
    for fn in sorted(glob.glob(os.path.join(HERE, "truth", "train", "known_*.json"))):
        d = json.load(open(fn)); out[d["unit_id"]] = dict(d, _file=os.path.basename(fn))
    for fn in sorted(glob.glob(os.path.join(HERE, "truth", "train", "r0_*.json"))):
        d = json.load(open(fn)); uid = re.sub(r"^r0_", "", d["unit_id"]); out[uid] = dict(d, unit_id=uid, _file=os.path.basename(fn))
    return out


def outcome_exclusions(truth: dict) -> tuple[list[int], list[str]]:
    """The outcome's own procedures (from evidence URLs) and notice ids (EF-/OLD- mentioned anywhere in the truth file): the
    predictor must not see the purchase it predicts."""
    txt = json.dumps(truth, ensure_ascii=False)
    procs = sorted({int(p) for p in re.findall(r"procedure/(\d+)/", txt) if int(p)})
    notes = sorted(set(re.findall(r"\b(?:EF|OLD)-\d+\b", txt)))
    return procs, notes


def train_units() -> list[dict]:
    units = []
    for uid, (name, bt, owners, users, aliases, comp, basis) in _UNITS.items():
        c = _completion(comp)
        units.append({"unit_id": uid, "name": name, "aliases": aliases, "building_type": bt, "owner_ids": owners, "user_ids": users,
                      "primary_buyer_id": owners[0], "completion": {"date": c.isoformat(), "basis": f"stated completion ({basis})"},
                      "prediction_date": minus_year(c).isoformat(), "split": "train", "split_reason": "forced-train (held-out / studied building)",
                      "construction_notices": None})
    return units

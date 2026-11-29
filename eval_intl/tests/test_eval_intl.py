"""Small tests for eval_intl: exam-country guard, parsers (API FT bag, main CPV, buyer names) and the token matcher."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from eval_intl import ted, build  # noqa: E402


class Guard(unittest.TestCase):
    def test_split(self):
        self.assertEqual(ted.EXAM, {"AUT", "BEL", "BGR", "CZE", "HUN", "MLT", "POL", "SVK", "ESP"})
        self.assertIn("FIN", ted.PRACTICE)
        self.assertEqual(build.split_of("ESP"), "exam")

    def test_equipment_query_exam_raises(self):
        for q in ["classification-cpv IN (33100000) AND buyer-country IN (POL)",
                  "classification-cpv IN (38000000) AND buyer-country IN (DEU ESP)",
                  "classification-cpv=331* AND buyer-country=AUT",
                  "classification-cpv IN (33100000)"]:               # no country restriction
            with self.assertRaises(ted.ExamCountryError, msg=q):
                ted.check_equipment_query(q)
        with self.assertRaises(ted.ExamCountryError):
            ted.search("classification-cpv IN (33100000) AND buyer-country IN (CZE)", ["publication-number"])

    def test_equipment_query_practice_ok(self):
        ted.check_equipment_query("classification-cpv IN (33100000 38000000) AND buyer-country IN (DEU) AND "
                                  + ted.EXCLUDE_EXAM)
        with self.assertRaises(ted.ExamCountryError):   # joint notices with exam co-buyers must be excluded
            ted.check_equipment_query("classification-cpv IN (33100000 38000000) AND buyer-country IN (DEU)")
        with self.assertRaises(ted.ExamCountryError):
            ted.check_equipment_query("classification-cpv IN (33100000) AND buyer-country IN (POL) AND " + ted.EXCLUDE_EXAM)
        ted.check_equipment_query("classification-cpv IN (45215140) AND buyer-country IN (POL)")  # anchors are fine

    def test_freeze_commit(self):
        with self.assertRaises(ted.ExamCountryError):
            ted.check_equipment_query("classification-cpv IN (33100000) AND buyer-country IN (POL)", "HEAD")
        ted.check_equipment_query("classification-cpv IN (33100000) AND buyer-country IN (POL)", "a" * 40)

    def test_outcome_country_guard(self):
        with self.assertRaises(ted.ExamCountryError):
            build.fetch_buyer_calls("ESP", "Servicio Andaluz de Salud", "20170101", "20200101")
        with self.assertRaises(ted.ExamCountryError):
            build.fetch_texts("BEL", ["1-2018"])
        with self.assertRaises(ted.ExamCountryError):
            ted.fetch_xml("1-2018", meta={"purpose": "outcome", "country": "HUN"})


NOTICE = {
    "publication-number": "1200-2018", "OL": ["DEU"],
    "buyer-name": {"deu": ["Kliniken Dr. Erler gGmbH"]}, "buyer-country": ["DEU"],
    "buyer-city": {"deu": ["Nürnberg"], "eng": ["Nuremberg"]},
    "notice-title": {"deu": "Deutschland-Nürnberg: Bau von Krankenhauseinrichtungen",
                     "eng": "Germany-Nuremberg: Hospital facilities construction work"},
    "classification-cpv": ["45215130", "45215140", "45223220"],
    "FT": [{"deu": "Deutschland\nNürnberg\nBau von Krankenhauseinrichtungen\nNot applicable\nHospital facilities "
                   "construction work\nKliniken Dr. Erler gGmbH\nKliniken Dr. Erler gGmbH, Nürnberg Erweiterung "
                   "und Strukturverbesserung OP, AWR und ZSVA LV 1.04 Rohbauarbeiten\nekk@erler-klinik.de\n"
                   "Kontumazgarten 4-18\nMickan General-Bau-Gesellschaft mbH\nHEALTH\nNeubau Bettenhaus Südflügel"},
           {"eng": "Germany\nNuremberg\nHospital facilities construction work\nNot applicable\nHEALTH"}],
}


class Parsers(unittest.TestCase):
    def test_free_text(self):
        s = build.clean_strings(NOTICE)
        self.assertIn("Neubau Bettenhaus Südflügel", s)
        self.assertTrue(any("Strukturverbesserung" in x for x in s))
        for junk in ["Not applicable", "Bau von Krankenhauseinrichtungen", "ekk@erler-klinik.de", "Kontumazgarten 4-18",
                     "Kliniken Dr. Erler gGmbH", "HEALTH", "Nürnberg", "Mickan General-Bau-Gesellschaft mbH"]:
            self.assertNotIn(junk, s)

    def test_main_cpv_from_title_label(self):
        self.assertEqual(build.main_cpv(NOTICE, {}), "45215140")
        self.assertEqual(build.family_of_anchor_cpv("45215140"), "health")
        lm = build.learn_label_map([{"notice-title": {"eng": "X-Y: Medical equipments"}, "classification-cpv": ["33100000", "33140000"]},
                                    {"notice-title": {"eng": "X-Z: Medical equipments"}, "classification-cpv": ["33100000", "33190000"]}])
        n = {"notice-title": {"eng": "X-Q: Medical equipments"}, "classification-cpv": ["33100000", "33140000"]}
        self.assertEqual(build.main_cpv(n, lm), "33100000")
        self.assertEqual(build.main_cpv({"main-classification-proc": ["33111000"]}, {}), "33111000")

    def test_outcome_families(self):
        self.assertEqual(build.family_of_outcome_cpv("33111000"), "health")
        self.assertIsNone(build.family_of_outcome_cpv("33141000"))
        self.assertEqual(build.family_of_outcome_cpv("38430000"), "lab")
        self.assertIsNone(build.family_of_outcome_cpv("38112100"))
        self.assertIsNone(build.family_of_outcome_cpv("38221000"))

    def test_buyer_norm(self):
        self.assertEqual(build.norm_buyer("Kliniken Dr. Erler gGmbH"), "kliniken dr erler")
        self.assertEqual(build.norm_buyer("Universitätsklinikum Hamburg-Eppendorf (UKE)"),
                         build.norm_buyer("Universitätsklinikum Hamburg Eppendorf"))
        self.assertEqual(build.norm_buyer("Region Skåne AB"), "region skåne")


class Tokens(unittest.TestCase):
    def test_tokens_and_matcher(self):
        toks = build.distinct_tokens(["Neubau Bettenhaus Südflügel am Klinikum Altötting"], buyer_tok=frozenset({"kliniken"}))
        self.assertEqual(toks, ["bettenhaus", "südflügel", "altötting"])   # generic words and short words dropped
        self.assertEqual(build.match_tokens(toks, "Lieferung von Medizintechnik für den Südflügel"), "südflügel")
        self.assertIsNone(build.match_tokens(toks, "Lieferung eines Computertomographen für das Klinikum"))
        self.assertIsNone(build.match_tokens(["altötting"], "Neubau Altöttingen"))  # whole tokens only


if __name__ == "__main__":
    unittest.main()

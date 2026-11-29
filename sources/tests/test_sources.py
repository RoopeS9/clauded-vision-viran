"""Small tests for the rules in sources/: the quote check's markup stripping, identifier tokens, dates, acceptance."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import verify as V  # noqa: E402
from sources import fetch2, visibility  # noqa: E402
from sources.croatia_schools.run import PAT  # noqa: E402
from sources.forward_money.run import NUM, wilson  # noqa: E402
from sources.grant_chain.run import tokens  # noqa: E402
from sources.traceback_money import accept, parse_date  # noqa: E402


class QuoteCheck(unittest.TestCase):
    def test_markup_removed_words_kept(self):
        page = "| **Project ID** | [ROHU00105](https://keep.eu/x) |\n|---|---|\n| Start | 2025-06-02 |"
        quote = "Project ID ROHU00105 Start 2025-06-02"
        self.assertTrue(V.quote_in(fetch2.strip_markup(quote), V._canon(fetch2.strip_markup(page))))

    def test_a_changed_word_fails(self):
        page = "The grant agreement was signed on 15 September 2023."
        self.assertFalse(V.quote_in(fetch2.strip_markup("The grant agreement was signed on 16 September 2023."), V._canon(fetch2.strip_markup(page))))

    def test_plain_rule_needs_both_sides_canonical(self):
        page = "3 587 546,80 zł „Zrównoważona gospodarka”\n24.03.2026"
        self.assertTrue(V.quote_in("3 587 546,80 zł „Zrównoważona gospodarka” 24.03.2026", V._canon(page)))


class Identifiers(unittest.TestCase):
    def test_polish_application_number(self):
        self.assertEqual(NUM.search("umowa nr KPOD.07.02-IP.10-0384/25/KPO/68/2025/364").group(0), "KPOD.07.02-IP.10-0384/25")

    def test_croatian_project_spellings_fold(self):
        keys = {((m.group(1) or "V0").upper(), m.group(2)) for s in ("NPOO.C3.1R1-I2.01.0003", "NPOO.C3.1.R1-I2.01.0003", "NPOO.C3.1.R1-I2.01-V1.0261")
                for m in PAT.finditer(s)}
        self.assertEqual(keys, {("V0", "0003"), ("V1", "0261")})

    def test_project_tokens_need_digits_and_length(self):
        self.assertEqual(tokens(["NextGenerationEU", "RRF-2.2.2-23-2023-00006 azonosítószámú projekt"]), {"RRF-2.2.2-23-2023-00006"})


class Dates(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_date("2025-05"), dt.date(2025, 5, 1))
        self.assertIsNone(parse_date("Not found: the date"))

    def test_money_acceptance_needs_verified_quote_and_date(self):
        ok = {"content": {"found": "yes", "decision_date": "2025-09-18", "start_date": ""}, "verified": True}
        self.assertEqual(accept(ok)[:2], (True, dt.date(2025, 9, 18)))
        self.assertFalse(accept(dict(ok, verified=False))[0])
        self.assertFalse(accept({"content": {"found": "yes", "decision_date": "", "start_date": ""}, "verified": True})[0])

    def test_visibility_trace_must_predate_the_tender(self):
        r = {"content": {"found": "yes", "page_published": "2026-07-10", "event_date": ""}, "verified": True}
        self.assertTrue(visibility.accept(r, "2026-07-31")[0])
        self.assertFalse(visibility.accept(r, "2026-07-10")[0])

    def test_wilson_interval(self):
        lo, hi = wilson(39, 102)
        self.assertAlmostEqual(lo, 0.29, places=2)
        self.assertAlmostEqual(hi, 0.48, places=2)


if __name__ == "__main__":
    unittest.main()

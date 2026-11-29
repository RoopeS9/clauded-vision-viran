# eval_intl results: the exam was not run (power check failed), and why

Protocol: `PROTOCOL.md` (committed before any exam-country outcome was fetched). Data, matchers, hand checks and cache audits:
`power.md`, `handcheck.json`, `cache_audit.txt`. No exam-country outcome was fetched or read by this test (one practice query returned three 2026
joint notices with an exam-country co-buyer; the file was deleted unread, the guard tightened, and the audit re-run: pass). Note: on 29 Nov a
different test (`sources/forward_money/`, the Polish funding-list test) fetched Polish medical-equipment calls; this exam was never run, so nothing
here is affected, but Poland can no longer serve as an unseen exam country for medical equipment.

## Summary
1. **Units built automatically from TED:** 1,928 hospital and lab building awards (2016-11 .. 2021-12) in 20 EU/EEA countries, 18,419
   later equipment calls by the same buyers in practice countries, in under an hour, no hand research.
2. **"Which call is for this building" is not readable in old TED data.** A loose name matcher found 365 named pairs but a hand check
   of 30 found only 5 right (strict matcher); the readable rule ("the call's title names the building or site") is 13 of 22 right but
   finds only 22 pairs in practice countries, so the exam would expect about 4 named calls against the protocol's bar of 30.
   Root cause: before eForms (2016–2023) the API gives no real title, description or duration, and the notice XML is behind a
   browser challenge.
3. **At buyer level there is no building signal.** A hospital's equipment calls are flat after its construction award and then rise
   48–72 months later, which is the calendar growth of TED volume, not the building (`power.md`, practice countries, 918 anchors,
   10,434 calls).
4. **Development numbers (readable matches, practice):** named hospital-equipment calls came a median 24 months after the
   construction award (p10–p90: 1–43 months, n = 22). Not a test.
5. **What would make it testable:** eForms-era anchors (2023-11 onward) carry titles, descriptions and durations; their equipment calls
   arrive 2025–2029. The protocol and code are ready to freeze predictions for them now and score them as the calls appear.

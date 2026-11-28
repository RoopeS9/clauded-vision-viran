# Freeze points (pre-registration record)

This session can push commits to its branch but not tags (GitHub refuses tag pushes from it with 403), so each freeze is recorded
here with its commit hash and time; the same names exist as local git tags and can be pushed from any clone with
`git tag -a <name> <hash> && git push origin <name>`.

| Name | Commit | Time (Helsinki) | What was frozen |
|---|---|---|---|
| (protocol draft) | ac1bca8 | 28 Nov, before 00:00 | units, split rule, ground-truth labels, predictors, metrics, pass criteria |
| `eval_v3-protocol` | 87a81f3 | 29 Nov 00:11 | the population (134 building units, 126 re-tender units), the buyer-hash split and forced-train list, protocol with counts; no test unit investigated |
| `eval_v3-frozen` | (pending) | target 04:00 | the v3 route rules, coverage check and re-tender window, learned on train only |

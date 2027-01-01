# Stemma

Count the witnesses behind the footnotes. By Xoniademi · MIT · Python 3.11+

A *stemma* traces how manuscripts descend from earlier copies. Replace a
manuscript with an intelligence report and the same problem turns up. Three
feeds repeat a claim. Somewhere upstream, two of them read the same digest.

Stemma finds a largest set of paths for one claim that share neither an
origin group nor a report. It returns the paths, an equally small cut that
severs all support, and every individual withdrawal that would lower the
count. You can check the count without trusting the optimiser.

## Run it

```sh
python3 -m unittest discover -s tests -v
python3 -m stemma_cti --at 30 < examples/echo.json
python3 -m stemma_cti --at 30 --remove r:feed1 < examples/echo.json
python3 -m stemma_cti --at 30 --remove r:digest < examples/echo.json
python3 -m stemma_cti --at 60 < examples/echo.json
```

The first snapshot has three current citations and two disjoint routes.
Losing feed1 leaves two routes. Losing digest leaves one. At second 60 the
local observation expires and all three citations are still there, supported
by a single origin group. The last two commands exit **3**, below quorum.
Exit 0 means quorum met. Exit 2 means invalid input or a limit violation.

For an installed command, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/stemma-cti --help
```

## What goes in

Supply a single UTF-8 JSON object per invocation. [The example](examples/echo.json)
uses synthetic Unix times to make the expiry visible. Give each distinct
assertion its own graph. An assertion might concern one particular version
of an application during a specific review. A report must support that exact
assertion to enter its graph.

- claim is an opaque ID. quorum is an integer from 1 to 4,096. cites lists
  unique report IDs used by the reviewer. A citation can outlive its backing.
- reports contains objects with a unique id and publication time at.
  An optional until is the first instant the report is ineligible.
  All times are UTC Unix seconds, integers from 0 through 2⁵³ − 1.
- Each observation has an origin. Reuse that group across all reports
  depending on the same underlying collection. Two products from one vendor
  may share a sensor. Different vendors can share one upstream tip.
- Each relay instead has a nonempty via list of alternative earlier or
  concurrent reports. Every parent must independently support the claim.
  All references must resolve and the graph must be acyclic. A relay with
  no live parent supplies no evidence. Unknown origins should be excluded or
  conservatively grouped and flagged for review.
- IDs use ASCII letters, digits, periods, underscores and hyphens, starting
  with a letter or digit. Maximum length 96. Use r: for reports and g: for
  groups only in output and withdrawals. Repeat --remove for joint losses.
- Cap input at 4 MiB, 4,096 reports and 16,384 via edges. Graph order does
  not affect the answer. One process handles one claim. For a batch, import
  assess and keep tenants and claims separate.

## Audit a result

```python
import json
from pathlib import Path
from stemma_cti import assess, verify_count

doc = json.loads(Path("examples/echo.json").read_text())
r = assess(doc, 30)
k = verify_count(doc, 30, r["paths"], r["cut"])
assert k == r["count"] == 2
assert "r:digest" in r["pivotal"]
assert "r:feed1" not in r["pivotal"]
```

Pin the original export, timestamp, withdrawals and quorum in the review
record. Use those trusted values for verification. Each path proves one
unit of support. Removing the cut and walking backward from all citations
must reach no origin. Since each disjoint path consumes a different cut
member, equal sizes settle the optimum. verify_count checks only this claim
about the count. Recompute assess for pivotal identities and other metadata.

## Why one cut misses things

Give each group and report a capacity-one edge between its entrance and
exit. All links between them have spare capacity. An iterative blocking-flow
algorithm finds a maximum flow. The input graph is acyclic, so the final flow
decomposes into complete paths. An early greedy path might need rerouting.
The paths printed here come from the final flow.

A gate unused by the flow can disappear without lowering the count. For a
used gate, its reverse residual edge is open. If its endpoints share a
strongly connected component there is a residual detour. Sending one unit
around the cycle frees the gate. Conversely, another equal flow avoiding
that gate would differ by a circulation containing that detour. This finds
all pivotal nodes in one extra graph pass, including those absent from the
particular minimum cut printed in the report.

A single withdrawal can lower the count by at most one. When fragile is
true the count equals quorum and each pivotal loss breaks it. Always rerun
for combinations. The union of individual effects is unreliable.

## Assumptions that can sink a review

The count is structural. It cannot establish truth, infer hidden copying
or measure statistical independence. It is an upper bound on the support
you can arrange under the declared alternatives. A report that needs two
sources together has AND semantics and cannot be represented as a relay.
A common author, platform or collection dependency absent from the graph
is invisible. Never auto-remove an application on this score.

Expiration here invalidates dependent paths, even if someone kept a copy.
Choose intervals for evidence admissibility. A timestamp is no substitute
for a versioned export of what the analyst knew then. Keep mappings and
proofs private. They reveal relationships even when names are pseudonyms.

[Deployment](OPERATIONS.md) · [Security](SECURITY.md) ·
[Related work on provenance](https://arxiv.org/abs/1006.1429).
A useful contribution is a minimal graph with a surprising withdrawal.
The tests include a slow enumerator so nobody has to take the fast path on faith.

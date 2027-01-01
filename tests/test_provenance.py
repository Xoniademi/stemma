from copy import deepcopy

import json
from pathlib import Path
import random
import unittest

from stemma_cti import assess, verify_count
from stemma_cti._input import decode

SAMPLE = json.loads(Path("examples/echo.json").read_text())


def pack(doc, removed=None):
    """Small-graph oracle. List every route and try every compatible packing."""
    paths = {}
    options = []
    for row in doc["reports"]:
        key = row["id"]
        if "origin" in row:
            starts = [{"g:"+row["origin"]}]
        else:
            starts = [route for parent in row["via"] for route in paths[parent]]
        paths[key] = [route | {"r:"+key} for route in starts]
        if key in doc["cites"]:
            options.extend(route for route in paths[key] if removed not in route)
    best = 0

    def visit(i, taken, n):
        nonlocal best
        best = max(best, n)
        for j in range(i, len(options)):
            if not taken & options[j]:
                visit(j+1, taken | options[j], n+1)

    visit(0, set(), 0)
    return best


class Provenance(unittest.TestCase):
    def test_oracle(self):
        rng = random.Random(601)
        for _ in range(350):
            rows = []
            ids = []
            all_nodes = set()
            for i in range(rng.randint(1, 8)):
                row = dict(id=str(i), at=0)
                if not i or rng.random() < .45:
                    row["origin"] = rng.choice("abcd")
                    all_nodes.add("g:"+row["origin"])
                else:
                    row["via"] = rng.sample(ids, rng.randint(1, min(3, i)))
                ids.append(str(i))
                all_nodes.add("r:"+str(i))
                rows.append(row)
            doc = dict(claim="x", quorum=2, reports=rows,
                       cites=rng.sample(ids, rng.randint(1, len(ids))))
            r = assess(doc, 1)
            self.assertEqual(r["count"], pack(doc))
            self.assertEqual(set(r["pivotal"]), {x for x in all_nodes if pack(doc, x)<r["count"]})
            self.assertEqual(assess(doc, 1, r["cut"])["count"], 0)
            rows.reverse()
            self.assertEqual(r, assess(doc, 1))

    def test_withdrawal(self):
        r = assess(SAMPLE, 30)
        self.assertEqual(r["count"], 2)
        self.assertEqual(assess(SAMPLE, 30, ["r:digest"])["count"], 1)
        self.assertEqual(assess(SAMPLE, 30, ["r:feed1"])["count"], 2)
        self.assertFalse(assess(SAMPLE, 60)["meets"])
        self.assertFalse(assess(SAMPLE, 12)["count"])
        self.assertTrue(assess(SAMPLE, 59)["meets"])

    def test_reroute(self):
        doc = dict(claim="a", quorum=2, cites=["x", "y"], reports=[
            dict(id="a", at=0, origin="a"), dict(id="b", at=0, origin="b"),
            dict(id="x", at=1, via=["a","b"]), dict(id="y", at=1, via=["a"])])
        self.assertTrue(assess(doc, 2)["meets"])

    def test_proof(self):
        r = assess(SAMPLE, 30)
        paths, cut = r["paths"], r["cut"]
        self.assertEqual(verify_count(SAMPLE, 30, paths, cut), 2)
        for p, c in ((paths*2, cut*2), ([], []), (paths, ["r:feed1","r:feed2"]),
                     ([paths[0], paths[0]], cut), ([["g:desk", "r:feed1"]], cut[:1])):
            with self.assertRaises(ValueError):
                verify_count(SAMPLE, 30, p, c)

    def test_deep_chain(self):
        rows = [dict(id="0", at=0, origin="lab")]
        rows += [dict(id=str(i), at=i, via=[str(i-1)]) for i in range(1,4096)]
        d = dict(claim="x", cites=["4095"], reports=rows, quorum=1)
        self.assertEqual(len(assess(d, 4096)["pivotal"]), 4097)

    def test_invalid(self):
        for replacement in ({"via":["digest"]}, {"via":["?"]}, {"via":["wire","wire"]},
                            {"at":True}, {"until":14}, {"at":8}, {"origin":"x"}):
            doc = deepcopy(SAMPLE)
            doc["reports"][3].update(replacement)
            with self.assertRaises(ValueError):
                assess(doc, 1)
        with self.assertRaises(ValueError):
            assess(SAMPLE, 3, ["g:missing"])
        with self.assertRaises(ValueError):
            decode(b'{"a":NaN}')

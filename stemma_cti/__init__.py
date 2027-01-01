"""Time-scoped evidence lineage. Each record concerns exactly one assertion."""
from collections import deque
import re

from ._input import require

SOURCE, SINK = 0, 1


def _id(value):
    require(type(value) is str and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}", value),
            "bad id")
    return value


def _time(value):
    require(type(value) is int and 0 <= value < 2**53, "invalid timestamp")
    return value


def _ids(values):
    require(type(values) is list and values, "missing references")
    require(len({_id(x) for x in values}) == len(values), "duplicate reference")
    return values


def _snapshot(doc, at, remove):
    _time(at)
    require(type(doc) is dict and set(doc) == {"claim", "reports", "cites", "quorum"},
            "bad claim")
    _id(doc["claim"])
    require(type(doc["quorum"]) is int and 1 <= doc["quorum"] <= 4096, "bad quorum")
    rows = doc["reports"]
    require(type(rows) is list and 1 <= len(rows) <= 4096, "report limit")
    records, groups = {}, set()
    size = 0
    for row in rows:
        require(type(row) is dict and {"id", "at"} <= row.keys()
                and row.keys() <= {"id", "at", "until", "origin", "via"}, "bad report")
        key = _id(row["id"])
        require(key not in records, "duplicate report")
        begin = _time(row["at"])
        if "until" in row:
            require(_time(row["until"]) > begin, "invalid interval")
        require(("via" in row) != ("origin" in row), "missing provenance")
        if "origin" in row:
            groups.add(_id(row["origin"]))
        else:
            size += len(_ids(row["via"]))
            require(size <= 16384, "edge limit")
        records[key] = row
    cites = _ids(doc["cites"])
    require(set(cites) <= records.keys(), "missing citation")
    # Validate the entire history, including hidden future and withdrawn reports.
    children = {key: [] for key in records}
    degrees = {}
    for key, row in records.items():
        parents = row.get("via", [])
        degrees[key] = len(parents)
        for parent in parents:
            require(parent in records and records[parent]["at"] <= row["at"],
                    "missing or later source")
            children[parent].append(key)
    q = deque(x for x in records if not degrees[x])
    count = 0
    while q:
        node = q.popleft()
        count += 1
        for child in children[node]:
            degrees[child] -= 1
            if degrees[child] == 0:
                q.append(child)
    require(count == len(records), "cycle")
    known = {"r:" + x for x in records} | {"g:" + x for x in groups}
    require(isinstance(remove, (list, tuple, set, frozenset))
            and all(type(x) is str and x in known for x in remove), "unknown withdrawal")
    removed = set(remove)
    parents = {"g:" + g: [] for g in sorted(groups) if "g:" + g not in removed}
    for key, row in sorted(records.items()):
        if "r:" + key in removed or row["at"] > at or row.get("until", 2**53) <= at:
            continue
        parents["r:" + key] = (["g:" + row["origin"]] if "origin" in row
                               else sorted("r:" + x for x in row["via"]))
    return {k: [v for v in vals if v in parents] for k, vals in parents.items()}, {
        "r:" + x for x in cites if "r:" + x in parents
    }


def _saturate(graph):
    """Dinic with an explicit path stack. All paths include a unit gate."""
    while True:
        level = {SOURCE: 0}
        q = deque([SOURCE])
        while q:
            v = q.popleft()
            for w, capacity in graph[v].items():
                if capacity and w not in level:
                    level[w] = level[v] + 1
                    q.append(w)
        if SINK not in level:
            return level
        # A used transition between gates is safe to skip for this phase.
        # Its upstream or downstream unit gate has just been exhausted.
        cursors = {v: iter(graph[v]) for v in level}
        path = [SOURCE]
        while path:
            v = path[-1]
            for w in cursors[v]:
                if graph[v][w] and level.get(w) == level[v] + 1:
                    path.append(w)
                    break
            else:
                path.pop()
                continue
            if w == SINK:
                for a, b in zip(path, path[1:]):
                    graph[a][b] -= 1
                    graph[b][a] += 1
                path = [SOURCE]


def _components(graph):
    """Iterative Kosaraju on residual edges. Handles chains beyond Python's stack."""
    rev = [[] for _ in graph]
    for v, edges in enumerate(graph):
        for w, cap in edges.items():
            if cap:
                rev[w].append(v)
    order, seen = [], set()
    for start in range(len(graph)):
        stack = [start]
        while stack:
            v = stack.pop()
            if v < 0:
                order.append(~v)
            elif v not in seen:
                seen.add(v)
                stack.append(~v)
                stack.extend(w for w, cap in graph[v].items() if cap and w not in seen)
    component = {}
    for start in reversed(order):
        stack = [start]
        while stack:
            v = stack.pop()
            if v not in component:
                component[v] = start
                stack.extend(rev[v])
    return component


def _flow(parents, cites):
    # Every report and every upstream collection group gets a unit gate.
    index = {name: 2*i+2 for i, name in enumerate(parents)}
    graph = [{} for _ in range(2*len(index)+2)]
    high = len(index) + 1
    edges = []

    def add(src, dst, cap=high):
        graph[src][dst] = cap
        graph[dst][src] = 0
        edges.append((src, dst))

    for name, ups in parents.items():
        v = index[name]
        add(v, v+1, 1)
        if name.startswith("g:"):
            add(SOURCE, v)
        for parent in ups:
            add(index[parent]+1, v)
        if name in cites:
            add(v+1, SINK)
    prev = _saturate(graph)
    cut = [name for name, v in index.items() if v in prev and v+1 not in prev]
    component = _components(graph)
    # Removing a used gate costs one path unless its flow can be rerouted
    # via a residual cycle. Its reverse edge already exists.
    pivotal = [name for name, v in index.items()
               if not graph[v][v+1] and component[v] != component[v+1]]
    # Decompose the final flow, never the augmentation history.
    used = [[] for _ in graph]
    for v, w in edges:
        if graph[w][v]:
            used[v].append(w)
    names = list(index)
    paths = []
    for v in used[SOURCE]:
        path = []
        while v != SINK:
            path.append(names[(v-2)//2])
            v = used[v+1][0]
        paths.append(path)
    return paths, cut, pivotal


def _check(parents, cites, paths, cut):
    """Independent primal/dual check. No flow or residual graph needed."""
    require(type(paths) is list and type(cut) is list and
            len(paths) == len(cut) <= len(cites), "sizes disagree")
    require(all(type(x) is str and x in parents for x in cut)
            and len(set(cut)) == len(cut), "bad cut")
    used = set()
    for path in paths:
        require(type(path) is list and 2 <= len(path) <= len(parents), "bad path")
        for i, node in enumerate(path):
            require(type(node) is str and node in parents and node not in used, "reused")
            require((path[i-1] in parents[node]) if i else node.startswith("g:"), "bad edge")
            used.add(node)
        require(path[-1] in cites, "bad endpoint")
    blocked = set(cut)
    todo = list(cites)
    while todo:
        v = todo.pop()
        if v not in blocked:
            require(not v.startswith("g:"), "incomplete cut")
            blocked.add(v)
            todo.extend(parents[v])


def verify_count(doc, at, paths, cut, remove=()):
    """Raise ValueError unless the supplied evidence certifies the optimum count."""
    _check(*_snapshot(doc, at, remove), paths, cut)
    return len(paths)


def assess(doc, at, remove=()):
    """Measure a claim at an instant, optionally withdrawing reports or groups."""
    parents, cites = _snapshot(doc, at, remove)
    paths, cut, pivotal = _flow(parents, cites)
    _check(parents, cites, paths, cut)
    return dict(claim=doc["claim"], at=at, removed=sorted(set(remove)),
                live_citations=len(cites), quorum=doc["quorum"], count=len(paths),
                meets=len(paths) >= doc["quorum"], paths=paths, cut=cut,
                pivotal=pivotal, fragile=len(paths) == doc["quorum"])

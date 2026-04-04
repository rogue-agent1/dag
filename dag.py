#!/usr/bin/env python3
"""dag - Directed acyclic graph with topological sort, critical path, and dependency resolution."""

import sys, json
from collections import defaultdict, deque

class DAG:
    def __init__(self):
        self.nodes = {}  # id -> {label, weight}
        self.edges = defaultdict(set)
        self.redges = defaultdict(set)

    def add_node(self, nid, label=None, weight=1):
        self.nodes[nid] = {'label': label or nid, 'weight': weight}

    def add_edge(self, src, dst):
        if src not in self.nodes: self.add_node(src)
        if dst not in self.nodes: self.add_node(dst)
        self.edges[src].add(dst)
        self.redges[dst].add(src)

    def topo_sort(self):
        indeg = {n: 0 for n in self.nodes}
        for n in self.nodes:
            for d in self.edges[n]:
                indeg[d] += 1
        q = deque(n for n, d in indeg.items() if d == 0)
        order = []
        while q:
            n = q.popleft()
            order.append(n)
            for d in self.edges[n]:
                indeg[d] -= 1
                if indeg[d] == 0:
                    q.append(d)
        if len(order) != len(self.nodes):
            return None  # cycle
        return order

    def has_cycle(self):
        return self.topo_sort() is None

    def critical_path(self):
        order = self.topo_sort()
        if not order: return None
        dist = {n: 0 for n in self.nodes}
        pred = {n: None for n in self.nodes}
        for n in order:
            for d in self.edges[n]:
                new_dist = dist[n] + self.nodes[d]['weight']
                if new_dist > dist[d]:
                    dist[d] = new_dist
                    pred[d] = n
        end = max(dist, key=dist.get)
        path = []
        while end is not None:
            path.append(end)
            end = pred[end]
        path.reverse()
        return path, dist[path[-1]]

    def layers(self):
        order = self.topo_sort()
        if not order: return None
        layer = {}
        for n in order:
            deps = self.redges[n]
            layer[n] = max((layer[d] for d in deps), default=-1) + 1
        result = defaultdict(list)
        for n, l in layer.items():
            result[l].append(n)
        return dict(sorted(result.items()))

    def roots(self):
        return [n for n in self.nodes if not self.redges[n]]

    def leaves(self):
        return [n for n in self.nodes if not self.edges[n]]

    def transitive_deps(self, nid):
        visited = set()
        q = deque(self.redges[nid])
        while q:
            n = q.popleft()
            if n in visited: continue
            visited.add(n)
            q.extend(self.redges[n])
        return visited

    def transitive_dependents(self, nid):
        visited = set()
        q = deque(self.edges[nid])
        while q:
            n = q.popleft()
            if n in visited: continue
            visited.add(n)
            q.extend(self.edges[n])
        return visited

def parse_dag(args):
    dag = DAG()
    for a in args:
        if '->' in a:
            src, dst = a.split('->', 1)
            if ':' in src:
                src, w = src.rsplit(':', 1)
                dag.add_node(src, weight=int(w))
            dag.add_edge(src, dst)
        elif ':' in a:
            nid, w = a.rsplit(':', 1)
            dag.add_node(nid, weight=int(w))
        else:
            dag.add_node(a)
    return dag

def cmd_sort(args):
    dag = parse_dag(args)
    order = dag.topo_sort()
    if order is None:
        print("ERROR: Cycle detected!", file=sys.stderr); sys.exit(1)
    print("Topological order:")
    for i, n in enumerate(order):
        print(f"  {i+1}. {dag.nodes[n]['label']}")

def cmd_layers(args):
    dag = parse_dag(args)
    layers = dag.layers()
    if layers is None:
        print("ERROR: Cycle detected!", file=sys.stderr); sys.exit(1)
    print("Execution layers (parallelizable within each):")
    for l, nodes in layers.items():
        labels = [dag.nodes[n]['label'] for n in nodes]
        print(f"  Layer {l}: {', '.join(labels)}")

def cmd_critical(args):
    dag = parse_dag(args)
    result = dag.critical_path()
    if result is None:
        print("ERROR: Cycle detected!", file=sys.stderr); sys.exit(1)
    path, cost = result
    labels = [dag.nodes[n]['label'] for n in path]
    print(f"Critical path (cost {cost}):")
    print(f"  {' → '.join(labels)}")

def cmd_deps(args):
    dag = parse_dag(args[:-1])
    target = args[-1]
    deps = dag.transitive_deps(target)
    dependents = dag.transitive_dependents(target)
    print(f"Node: {target}")
    print(f"Dependencies ({len(deps)}): {', '.join(sorted(deps)) or '(none)'}")
    print(f"Dependents ({len(dependents)}): {', '.join(sorted(dependents)) or '(none)'}")

def cmd_validate(args):
    dag = parse_dag(args)
    has_cycle = dag.has_cycle()
    roots = dag.roots()
    leaves = dag.leaves()
    print(f"Nodes: {len(dag.nodes)}")
    print(f"Edges: {sum(len(v) for v in dag.edges.values())}")
    print(f"Cycle: {'YES ✗' if has_cycle else 'No ✓'}")
    print(f"Roots: {', '.join(roots)}")
    print(f"Leaves: {', '.join(leaves)}")
    sys.exit(1 if has_cycle else 0)

CMDS = {
    'sort': (cmd_sort, 'A->B C->D ... — topological sort'),
    'layers': (cmd_layers, 'A->B ... — parallel execution layers'),
    'critical': (cmd_critical, 'A:W->B B:W->C ... — critical path'),
    'deps': (cmd_deps, 'A->B ... NODE — transitive dependencies'),
    'validate': (cmd_validate, 'A->B ... — validate DAG (cycle detection)'),
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print("Usage: dag <command> [args...]")
        for n, (_, d) in sorted(CMDS.items()):
            print(f"  {n:10s} {d}")
        sys.exit(0)
    cmd = sys.argv[1]
    if cmd not in CMDS: print(f"Unknown: {cmd}", file=sys.stderr); sys.exit(1)
    CMDS[cmd][0](sys.argv[2:])

if __name__ == '__main__':
    main()

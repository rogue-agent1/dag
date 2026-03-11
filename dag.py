#!/usr/bin/env python3
"""dag — DAG with cycle detection, topological sort, critical path. Zero deps."""
from collections import deque

class DAG:
    def __init__(self):
        self.nodes = {}  # node -> {'edges': [(target, weight)], 'data': any}

    def add_node(self, name, data=None):
        self.nodes.setdefault(name, {'edges': [], 'data': data})

    def add_edge(self, src, dst, weight=1):
        self.add_node(src); self.add_node(dst)
        if self._creates_cycle(src, dst):
            raise ValueError(f"Edge {src}->{dst} would create cycle")
        self.nodes[src]['edges'].append((dst, weight))

    def _creates_cycle(self, src, dst):
        visited = set()
        stack = [dst]
        while stack:
            node = stack.pop()
            if node == src: return True
            if node in visited: continue
            visited.add(node)
            stack.extend(t for t, _ in self.nodes.get(node, {}).get('edges', []))
        return False

    def topo_sort(self):
        in_degree = {n: 0 for n in self.nodes}
        for n in self.nodes:
            for t, _ in self.nodes[n]['edges']:
                in_degree[t] += 1
        q = deque(n for n in self.nodes if in_degree[n] == 0)
        result = []
        while q:
            node = q.popleft()
            result.append(node)
            for t, _ in self.nodes[node]['edges']:
                in_degree[t] -= 1
                if in_degree[t] == 0: q.append(t)
        return result if len(result) == len(self.nodes) else None

    def critical_path(self):
        order = self.topo_sort()
        if not order: return None, 0
        dist = {n: 0 for n in self.nodes}
        pred = {n: None for n in self.nodes}
        for node in order:
            for target, weight in self.nodes[node]['edges']:
                if dist[node] + weight > dist[target]:
                    dist[target] = dist[node] + weight
                    pred[target] = node
        end = max(dist, key=dist.get)
        path = []
        while end:
            path.append(end)
            end = pred[end]
        return path[::-1], dist[path[0]]

    def ancestors(self, node):
        result = set()
        for n in self.nodes:
            for t, _ in self.nodes[n]['edges']:
                if t == node: result.add(n); result |= self.ancestors(n)
        return result

    def descendants(self, node):
        result = set()
        for t, _ in self.nodes[node]['edges']:
            result.add(t); result |= self.descendants(t)
        return result

def main():
    dag = DAG()
    tasks = [("design",3),("frontend",5),("backend",8),("database",4),
             ("testing",3),("deploy",1)]
    for name, dur in tasks:
        dag.add_node(name, dur)
    dag.add_edge("design","frontend",5); dag.add_edge("design","backend",8)
    dag.add_edge("design","database",4); dag.add_edge("frontend","testing",3)
    dag.add_edge("backend","testing",3); dag.add_edge("database","backend",8)
    dag.add_edge("testing","deploy",1)
    print("DAG (Project Schedule):\n")
    print(f"  Topo order: {dag.topo_sort()}")
    path, length = dag.critical_path()
    print(f"  Critical path: {' -> '.join(path)} (length={length})")
    print(f"  Ancestors of testing: {dag.ancestors('testing')}")
    print(f"  Descendants of design: {dag.descendants('design')}")
    try:
        dag.add_edge("deploy", "design")
    except ValueError as e:
        print(f"  Cycle detection: {e}")

if __name__ == "__main__":
    main()

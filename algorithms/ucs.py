
import heapq
import networkx as nx
from typing import List, Tuple, Set


class UniformCostSearch:
    def __init__(self, graph):
        self.graph = graph
        self.explored_edges = []
        self.blocked_roads = []

    def search(self, start, goal):
        
        self.explored_edges = []
        self.blocked_roads = []

        if start == goal:
            return [start], 0

        frontier = [(0, start, [start])]
        explored = set()

        best_cost = {start: 0}

        def _get_edge_length_and_blocked(u, v):
            
            try:
                edges_data = self.graph[u][v]
            except Exception:
                return None, True

            candidates = []
            if isinstance(edges_data, dict):
                for key, attr in edges_data.items():
                    blocked = attr.get('blocked', False)
                    length = attr.get('length', None)
                    if length is None:
                        n1 = self.graph.nodes.get(u, {})
                        n2 = self.graph.nodes.get(v, {})
                        lx = n1.get('x')
                        ly = n1.get('y')
                        rx = n2.get('x')
                        ry = n2.get('y')
                        try:
                            if lx is not None and ly is not None and rx is not None and ry is not None:
                                dx = lx - rx
                                dy = ly - ry
                                length = (dx * dx + dy * dy) ** 0.5
                            else:
                                length = 1
                        except Exception:
                            length = 1
                    candidates.append((blocked, float(length)))
            else:
                attr = edges_data
                blocked = attr.get('blocked', False)
                length = attr.get('length', None)
                if length is None:
                    n1 = self.graph.nodes.get(u, {})
                    n2 = self.graph.nodes.get(v, {})
                    lx = n1.get('x')
                    ly = n1.get('y')
                    rx = n2.get('x')
                    ry = n2.get('y')
                    try:
                        if lx is not None and ly is not None and rx is not None and ry is not None:
                            dx = lx - rx
                            dy = ly - ry
                            length = (dx * dx + dy * dy) ** 0.5
                        else:
                            length = 1
                    except Exception:
                        length = 1
                candidates.append((blocked, float(length)))

            non_blocked = [l for b, l in candidates if not b]
            if non_blocked:
                return min(non_blocked), False

            blocked_lengths = [l for b, l in candidates]
            if blocked_lengths:
                return min(blocked_lengths), True

            return None, True

        while frontier:
            cost, current, path = heapq.heappop(frontier)

            if current in explored:
                continue

            explored.add(current)

            if current == goal:
                return path, cost

            for neighbor in self.graph.neighbors(current):
                if neighbor in explored:
                    continue

                edge_length, blocked = _get_edge_length_and_blocked(current, neighbor)

                if edge_length is None or blocked:
                    self.blocked_roads.append((current, neighbor))
                    continue

                self.explored_edges.append((current, neighbor))
                new_cost = cost + edge_length

                if neighbor not in best_cost or new_cost < best_cost[neighbor]:
                    best_cost[neighbor] = new_cost
                    heapq.heappush(frontier, (new_cost, neighbor, path + [neighbor]))

        return None, 0

    def _build_shortest_graph(self):
        """Build a DiGraph with a single weight per u->v representing shortest non-blocked edge."""
        Gk = nx.DiGraph()
        for u, v in self.graph.edges():
            try:
                edges_data = self.graph[u][v]
            except Exception:
                continue

            candidates = []
            if isinstance(edges_data, dict):
                for key, attr in edges_data.items():
                    blocked = attr.get('blocked', False)
                    length = attr.get('length', None)
                    if length is None:
                        n1 = self.graph.nodes.get(u, {})
                        n2 = self.graph.nodes.get(v, {})
                        lx = n1.get('x')
                        ly = n1.get('y')
                        rx = n2.get('x')
                        ry = n2.get('y')
                        try:
                            if lx is not None and ly is not None and rx is not None and ry is not None:
                                dx = lx - rx
                                dy = ly - ry
                                length = (dx * dx + dy * dy) ** 0.5
                            else:
                                length = 1.0
                        except Exception:
                            length = 1.0
                    candidates.append((blocked, float(length)))
            else:
                attr = edges_data
                blocked = attr.get('blocked', False)
                length = attr.get('length', None)
                if length is None:
                    n1 = self.graph.nodes.get(u, {})
                    n2 = self.graph.nodes.get(v, {})
                    lx = n1.get('x')
                    ly = n1.get('y')
                    rx = n2.get('x')
                    ry = n2.get('y')
                    try:
                        if lx is not None and ly is not None and rx is not None and ry is not None:
                            dx = lx - rx
                            dy = ly - ry
                            length = (dx * dx + dy * dy) ** 0.5
                        else:
                            length = 1.0
                    except Exception:
                        length = 1.0
                candidates.append((blocked, float(length)))

            non_blocked = [l for b, l in candidates if not b]
            if non_blocked:
                Gk.add_edge(u, v, weight=min(non_blocked))
            else:
                pass
        return Gk

    def search_k(self, start, goal, k=3, exclude_paths=None):
        """Return up to k shortest paths by repeatedly finding the current shortest
        path and removing its edges from the temporary graph so subsequent searches
        avoid previously-used edges (simulating those being blocked)."""
        Gk = self._build_shortest_graph()

        if exclude_paths:
            for ex_path in exclude_paths:
                for u, v in zip(ex_path[:-1], ex_path[1:]):
                    if Gk.has_edge(u, v):
                        Gk.remove_edge(u, v)

        results = []

        for _ in range(k):
            try:
                path = nx.shortest_path(Gk, start, goal, weight='weight')
            except Exception:
                break

            dist = 0.0
            for u, v in zip(path[:-1], path[1:]):
                w = Gk[u][v].get('weight', 0.0) if Gk.has_edge(u, v) else 0.0
                dist += float(w)

            results.append((path, dist))

            for u, v in zip(path[:-1], path[1:]):
                if Gk.has_edge(u, v):
                    Gk.remove_edge(u, v)

            if not nx.has_path(Gk, start, goal):
                break

        blocked = []
        for u, v, data in self.graph.edges(data=True):
            if data.get('blocked'):
                blocked.append((u, v))
        self.blocked_roads = blocked
        self.explored_edges = []
        return results

    def get_explored_edges(self):
        """Return list of explored edges"""
        return self.explored_edges

    def get_blocked_roads(self):
        """Return list of blocked roads encountered"""
        return self.blocked_roads

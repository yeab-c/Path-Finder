

import networkx as nx
import math


class AStarSearch:
    def __init__(self, graph):
        self.graph = graph
        self.explored_edges = []
        self.blocked_roads = []

    def search(self, start, goal):
      
        self.explored_edges = []
        self.blocked_roads = []

        if start == goal:
            return [start], 0

        import math

        def _is_latlon(x, y):
            return -90 <= y <= 90 and -180 <= x <= 180

        def _haversine(lat1, lon1, lat2, lon2):
            from math import radians, sin, cos, sqrt, atan2
            R = 6371000.0
            phi1 = radians(lat1)
            phi2 = radians(lat2)
            dphi = radians(lat2 - lat1)
            dlambda = radians(lon2 - lon1)
            a = sin(dphi / 2.0) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2.0) ** 2
            c = 2 * atan2(sqrt(a), sqrt(1 - a))
            return R * c

        def heuristic(u, v):
            udata = self.graph.nodes.get(u, {})
            vdata = self.graph.nodes.get(v, {})
            if 'x' in udata and 'y' in udata and 'x' in vdata and 'y' in vdata:
                ux, uy = udata.get('x'), udata.get('y')
                vx, vy = vdata.get('x'), vdata.get('y')
                if _is_latlon(ux, uy) and _is_latlon(vx, vy):
                    return _haversine(uy, ux, vy, vx)
                dx = ux - vx
                dy = uy - vy
                return math.hypot(dx, dy)
            return 0

        frontier = [(heuristic(start, goal), 0.0, start, [start])]
        best_g = {start: 0.0}
        explored = set()

        import heapq

        while frontier:
            f, g, current, path = heapq.heappop(frontier)

            if current in explored:
                continue
            explored.add(current)

            if current == goal:
                return path, g

            for neighbor in self.graph.neighbors(current):
                if neighbor in explored:
                    continue

                try:
                    edges_data = self.graph[current][neighbor]
                except Exception:
                    continue

                candidates = []
                if isinstance(edges_data, dict):
                    for key, attr in edges_data.items():
                        candidates.append(attr)
                else:
                    candidates.append(edges_data)

                lengths = []
                blocked_all = True
                for attr in candidates:
                    blocked = attr.get('blocked', False)
                    length = attr.get('length', None)
                    if length is None:
                        udata = self.graph.nodes.get(current, {})
                        vdata = self.graph.nodes.get(neighbor, {})
                        ux, uy = udata.get('x'), udata.get('y')
                        vx, vy = vdata.get('x'), vdata.get('y')
                        try:
                            if ux is not None and uy is not None and vx is not None and vy is not None:
                                length = math.hypot(ux - vx, uy - vy)
                            else:
                                length = 1.0
                        except Exception:
                            length = 1.0
                    length = float(length)
                    lengths.append((blocked, length))
                    if not blocked:
                        blocked_all = False

                if blocked_all:
                    self.blocked_roads.append((current, neighbor))
                    continue

                non_blocked = [l for b, l in lengths if not b]
                edge_length = min(non_blocked) if non_blocked else min([l for _, l in lengths])

                self.explored_edges.append((current, neighbor))
                new_g = g + edge_length

                if neighbor not in best_g or new_g < best_g[neighbor]:
                    best_g[neighbor] = new_g
                    heapq.heappush(frontier, (new_g + heuristic(neighbor, goal), new_g, neighbor, path + [neighbor]))

        return None, 0

    def _build_shortest_graph(self):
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
                        udata = self.graph.nodes.get(u, {})
                        vdata = self.graph.nodes.get(v, {})
                        ux, uy = udata.get('x'), udata.get('y')
                        vx, vy = vdata.get('x'), vdata.get('y')
                        try:
                            if ux is not None and uy is not None and vx is not None and vy is not None:
                                length = math.hypot(ux - vx, uy - vy)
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
                    udata = self.graph.nodes.get(u, {})
                    vdata = self.graph.nodes.get(v, {})
                    ux, uy = udata.get('x'), udata.get('y')
                    vx, vy = vdata.get('x'), vdata.get('y')
                    try:
                        if ux is not None and uy is not None and vx is not None and vy is not None:
                            length = math.hypot(ux - vx, uy - vy)
                        else:
                            length = 1.0
                    except Exception:
                        length = 1.0
                candidates.append((blocked, float(length)))

            non_blocked = [l for b, l in candidates if not b]
            if non_blocked:
                Gk.add_edge(u, v, weight=min(non_blocked))
        return Gk

    def search_k(self, start, goal, k=3, exclude_paths=None):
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
        return self.explored_edges

    def get_blocked_roads(self):
        return self.blocked_roads

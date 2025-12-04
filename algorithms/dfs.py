
class DepthFirstSearch:
    def __init__(self, graph, node_to_place=None, max_places=7):
        self.graph = graph
        self.node_to_place = node_to_place or {}
        self.max_places = max_places
        self.explored_edges = []
        self.blocked_roads = []

    def search(self, start, goal):
        """Depth-limited DFS: backtracks when a path reaches 7 nodes."""
        self.explored_edges = []
        self.blocked_roads = []

        if start == goal:
            return [start], 0

        stack = [(start, [start], 0.0)]
        visited = set()

        while stack:
            node, path, cost = stack.pop()

            if node in visited:
                continue
            visited.add(node)

            if node == goal:
                return path, cost

            places_seen = set()
            places_seen = set()
            for n in path:
                pname = self.node_to_place.get(n)
                if pname:
                    places_seen.add(pname)
            if len(places_seen) >= self.max_places:
                continue

            for neighbor in self.graph.neighbors(node):
                if neighbor in visited:
                    continue

                try:
                    edges_data = self.graph[node][neighbor]
                except Exception:
                    continue

                candidates = []
                if isinstance(edges_data, dict):
                    for k, attr in edges_data.items():
                        candidates.append(attr)
                else:
                    candidates.append(edges_data)

                lengths = []
                blocked_all = True
                for attr in candidates:
                    blocked = attr.get('blocked', False)
                    length = attr.get('length', None)
                    if length is None:
                        n1 = self.graph.nodes.get(node, {})
                        n2 = self.graph.nodes.get(neighbor, {})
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
                    lengths.append((blocked, float(length)))
                    if not blocked:
                        blocked_all = False

                if blocked_all:
                    self.blocked_roads.append((node, neighbor))
                    continue

                edge_length = min(l for b, l in lengths if not b)

                self.explored_edges.append((node, neighbor))
                new_places = set(places_seen)
                p = self.node_to_place.get(neighbor)
                if p:
                    new_places.add(p)
                if len(new_places) > self.max_places:
                    continue
                stack.append((neighbor, path + [neighbor], cost + edge_length))

        return None, 0

    def get_explored_edges(self):
        return self.explored_edges

    def get_blocked_roads(self):
        return self.blocked_roads


import osmnx as ox
import networkx as nx
import os


class OSMGraphManager:
    def __init__(self, place_name="Addis Ababa, Ethiopia", graph_file="addis_graph.graphml"):
        self.place_name = place_name
        self.graph_file = graph_file
        self.G_proj = None
        self.G_latlon = None

        self.places = {
            "Gotera": (8.9806, 38.7578),
            "Somale Tera": (9.0320, 38.7469),
            "Mercato": (9.0368, 38.7237),
            "Dembel": (9.0050, 38.7636),
            "Lem Hotel": (9.0183, 38.7928),
            "Shola": (9.0267, 38.7919),
            "Jemo": (8.9542, 38.7203),
            "Lideta": (9.0247, 38.7308),
            "Kirkos": (9.0047, 38.7544),
            "St Gebriel Hospital": (9.0103, 38.7889),
            "Tor hailoch": (9.0089, 38.7261),
            "Beherawi": (9.0175, 38.7528),
            "Sidist Kilo": (9.0458, 38.7650),
            "Urael": (9.0078, 38.7739),
            "Bole Airport": (8.9836, 38.7889),
            "Bole": (8.9947, 38.7869),
            "Afincho Ber": (9.0478, 38.7508),
            "Sheraton": (9.0189, 38.7594),
            "Sheger Bank": (9.0236, 38.7558),
            "Arat Kilo": (9.0319, 38.7631),
            "Jan Meda": (9.0411, 38.7689),
            "Black Lion Hospital": (9.0205, 38.7502),
            "Zewditu Hospital": (9.0303, 38.7461),
            "Yekatit 12 Hospital": (9.0446, 38.7602),
            "Legehar": (9.0142, 38.7531),
            "Autobus Tera": (9.0368, 38.7237),
            "Friendship Park": (9.0248, 38.7586),
            "Kera": (8.9914, 38.7516),
            "Adey Ababa Stadium": (9.0050, 38.7889),
            "Kebena": (9.0317, 38.7814),
        }

        self.place_to_node = {}
        self.node_to_place = {}

    def load_or_download_graph(self):
        """Load graph from file or download if not exists"""
        if os.path.exists(self.graph_file):
            print(f"Loading graph from {self.graph_file}...")
            self.G_proj = ox.load_graphml(self.graph_file)
        else:
            print(f"Downloading graph for {self.place_name}...")
            self.G_proj = ox.graph_from_place(
                self.place_name,
                network_type='drive',
                simplify=True
            )
            ox.save_graphml(self.G_proj, self.graph_file)
            print(f"Graph saved to {self.graph_file}")

        self.G_proj = ox.project_graph(self.G_proj)
        self.G_latlon = ox.project_graph(self.G_proj, to_crs='EPSG:4326')

        self._map_places_to_nodes()

        print(f"Graph loaded: {len(self.G_proj.nodes)} nodes, {len(self.G_proj.edges)} edges")
        print(f"Mapped {len(self.place_to_node)} places to nodes")

        return self.G_proj, self.G_latlon

    def _map_places_to_nodes(self):
        """Map place names to nearest graph nodes"""
        G_for_lookup = self.G_latlon if self.G_latlon is not None else self.G_proj

        for place_name, (lat, lon) in self.places.items():
            try:
                chosen_node = None
                nearest_node = ox.nearest_nodes(G_for_lookup, lon, lat)

                if nearest_node not in self.node_to_place:
                    chosen_node = nearest_node
                else:
                    candidates = []
                    for node_id, data in G_for_lookup.nodes(data=True):
                        node_lat = data.get('y')
                        node_lon = data.get('x')
                        if node_lat is None or node_lon is None:
                            continue
                        d = self._haversine(lat, lon, node_lat, node_lon)
                        candidates.append((d, node_id))
                    candidates.sort(key=lambda x: x[0])

                    for d, node_id in candidates:
                        if node_id not in self.node_to_place:
                            chosen_node = node_id
                            break

                    if chosen_node is None:
                        chosen_node = nearest_node

                if chosen_node is not None:
                    self.place_to_node[place_name] = chosen_node
                    self.node_to_place[chosen_node] = place_name

                    data = G_for_lookup.nodes[chosen_node]
                    node_lat = data.get('y')
                    node_lon = data.get('x')
                    if node_lat is not None and node_lon is not None:
                        self.places[place_name] = (node_lat, node_lon)
            except Exception:
                try:
                    best_node = None
                    best_dist = float('inf')
                    for node_id, data in (G_for_lookup.nodes(data=True)):
                        node_lat = data.get('y')
                        node_lon = data.get('x')
                        if node_lat is None or node_lon is None:
                            continue
                        d = self._haversine(lat, lon, node_lat, node_lon)
                        if d < best_dist:
                            best_dist = d
                            best_node = node_id

                    if best_node is not None:
                        self.place_to_node[place_name] = best_node
                        self.node_to_place[best_node] = place_name

                        data = G_for_lookup.nodes[best_node]
                        node_lat = data.get('y')
                        node_lon = data.get('x')
                        if node_lat is not None and node_lon is not None:
                            self.places[place_name] = (node_lat, node_lon)

                        chosen_node = None
                        if best_node not in self.node_to_place:
                            chosen_node = best_node
                        else:
                            candidates = []
                            for node_id, data2 in G_for_lookup.nodes(data=True):
                                node_lat2 = data2.get('y')
                                node_lon2 = data2.get('x')
                                if node_lat2 is None or node_lon2 is None:
                                    continue
                                d = self._haversine(lat, lon, node_lat2, node_lon2)
                                candidates.append((d, node_id))
                            candidates.sort(key=lambda x: x[0])
                            for d, node_id in candidates:
                                if node_id not in self.node_to_place:
                                    chosen_node = node_id
                                    break

                        if chosen_node is None:
                            chosen_node = best_node

                        self.place_to_node[place_name] = chosen_node
                        self.node_to_place[chosen_node] = place_name

                        data = G_for_lookup.nodes[chosen_node]
                        node_lat = data.get('y')
                        node_lon = data.get('x')
                        if node_lat is not None and node_lon is not None:
                            self.places[place_name] = (node_lat, node_lon)
                    else:
                        print(f"Warning: Could not map {place_name}: no candidate nodes with coords")
                except Exception as e:
                    print(f"Warning: Could not map {place_name}: {e}")

    def get_projected_graph(self):
        """Get the projected graph (for distance calculations)"""
        if self.G_proj is None:
            self.load_or_download_graph()
        return self.G_proj

    def get_latlon_graph(self):
        """Get the lat/lon graph (for visualization)"""
        if self.G_latlon is None:
            self.load_or_download_graph()
        return self.G_latlon

    def get_place_names(self):
        """Get sorted list of place names"""
        return sorted(self.places.keys())

    def get_node_from_place(self, place_name):
        """Get node ID from place name"""
        return self.place_to_node.get(place_name)

    def get_place_from_node(self, node_id):
        """Get place name from node ID (if mapped)"""
        return self.node_to_place.get(node_id, None)

    def get_all_node_names(self):
        """Get all node IDs as strings for autocomplete (deprecated - use get_place_names)"""
        G = self.get_projected_graph()
        return [str(node) for node in G.nodes()]

    def find_nearest_node(self, lat, lon):
        """Find nearest node to given coordinates"""
        G_latlon = self.get_latlon_graph()

        try:
            nearest = ox.nearest_nodes(G_latlon, lon, lat)
            return nearest
        except Exception:
            best_node = None
            best_dist = float('inf')
            for node_id, data in G_latlon.nodes(data=True):
                node_lat = data.get('y')
                node_lon = data.get('x')
                if node_lat is None or node_lon is None:
                    continue
                d = self._haversine(lat, lon, node_lat, node_lon)
                if d < best_dist:
                    best_dist = d
                    best_node = node_id
            return best_node
        return nearest

    def get_node_coordinates(self, node_id):
        """Get lat/lon coordinates of a node"""
        G_latlon = self.get_latlon_graph()
        if node_id in G_latlon.nodes:
            return G_latlon.nodes[node_id]['y'], G_latlon.nodes[node_id]['x']
        return None, None

    def _haversine(self, lat1, lon1, lat2, lon2):
        """Return distance in meters between two lat/lon points using haversine formula"""
        from math import radians, sin, cos, sqrt, atan2

        R = 6371000
        phi1 = radians(lat1)
        phi2 = radians(lat2)
        dphi = radians(lat2 - lat1)
        dlambda = radians(lon2 - lon1)

        a = sin(dphi / 2.0) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2.0) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))

        return R * c

    def add_random_blocked_roads(self, num_blocked=5):
        """Add some random blocked roads for demonstration"""
        import random
        G_proj = self.get_projected_graph()
        edges = list(G_proj.edges())

        blocked_edges = random.sample(edges, min(num_blocked, len(edges)))

        for u, v in blocked_edges:
            if G_proj.has_edge(u, v):
                G_proj[u][v][0]['blocked'] = True

        for u, v in blocked_edges:
            if self.G_latlon.has_edge(u, v):
                self.G_latlon[u][v][0]['blocked'] = True

        return blocked_edges

    def get_path_with_place_names(self, path, start_place=None, goal_place=None, threshold_m=200.0, max_places=None):

        if not path:
            out = []
            if start_place:
                out.append(start_place)
            if goal_place and goal_place != start_place:
                out.append(goal_place)
            return out

        threshold_m = 500.0
        included = set()
        result = []

        for node in path:
            n_lat, n_lon = self.get_node_coordinates(node)
            if n_lat is None or n_lon is None:
                continue

            for place_name, (p_lat, p_lon) in self.places.items():
                if place_name in included:
                    continue
                try:
                    dist = self._haversine(n_lat, n_lon, float(p_lat), float(p_lon))
                except Exception:
                    continue
                if dist <= threshold_m:
                    if len(result) == 0 or result[-1] != place_name:
                        result.append(place_name)
                    included.add(place_name)
                    if max_places is not None and len(result) >= max_places:
                        break

        if start_place:
            if len(result) == 0 or result[0] != start_place:
                if start_place in result:
                    result.remove(start_place)
                    result.insert(0, start_place)
                else:
                    result.insert(0, start_place)

        if goal_place:
            if len(result) == 0 or result[-1] != goal_place:
                if goal_place in result:
                    result.remove(goal_place)
                    result.append(goal_place)
                else:
                    result.append(goal_place)

        if max_places is not None and len(result) > max_places:
            trimmed = result[:max_places]
            if start_place and start_place not in trimmed:
                trimmed.insert(0, start_place)
                trimmed = trimmed[:max_places]
            if goal_place and goal_place not in trimmed:
                if len(trimmed) < max_places:
                    trimmed.append(goal_place)
                else:
                    trimmed[-1] = goal_place
            result = trimmed

        final = []
        last = None
        for p in result:
            if p != last:
                final.append(p)
                last = p

        return final



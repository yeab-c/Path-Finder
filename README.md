**Project**: Addis Ababa Path Finder

**Quick Start**
- **Python**: 3.10+ recommended (project tested on CPython 3.13 in this workspace).
- Create and activate a virtual environment (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

- Install dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install osmnx networkx folium branca
```

- (Optional) For improved fuzzy matching (faster/better):

```powershell
python -m pip install rapidfuzz
```

- Run the GUI (PowerShell):

```powershell
python "c:(your_path)/Path Finder/main.py"
```


**Files & What They Do (Detailed)**
- **`main.py`**: The Tkinter GUI and program orchestrator.
  - Starts background graph loading and populates the UI with place names.
  - UI components: algorithm selector (`UCS`, `A*`, `DFS`), start and goal `Combobox` inputs with live autocomplete, a "Find Path" button, and a result text area.
  - Input handling and mapping:
    - If a selected place matches a known place name, it is mapped to the corresponding graph node.
    - If the input is an integer that exists as a node id in the projected graph, it will be used directly.
    - If the input looks like `lat,lon`, the nearest node is found by geographic (lat/lon) proximity.
    - If an input cannot be mapped, the UI offers close-match suggestions (using `difflib.get_close_matches`) and, on user acceptance, writes the suggestion back into the combobox and uses that node.
  - Execution flow:
    - Runs a primary search to capture the optimal path and the algorithm's explored edges / blocked roads.
    - After the primary search, it asks the algorithm implementation for alternative paths (2nd-best, etc.) using an edge-removal strategy (see algorithms section).
  - Displays mapping and status messages in the results text area and opens a folium map in the browser.

- **`data/osm_graph.py`**: Graph loading and place↔node utilities.
  - Provides `load_or_download_graph()` that returns two graphs:
    - a **projected graph** (used for metric computations like Euclidean distances), and
    - a **lat/lon graph** (used for map visualization; nodes have `y` = lat and `x` = lon).
  - Place-to-node mapping: keeps `place_to_node` and `node_to_place` mappings so human-friendly place names can be converted to node IDs and vice versa.
  - `find_nearest_node(lat, lon)`: returns a nearest node in the lat/lon graph.
  - `get_node_coordinates(node_id)`: returns `(lat, lon)` for the node used by the visualizer.
  - `add_random_blocked_roads(num_blocked)`: (used by the UI) selects a set of edges to treat as globally blocked (simulates closures).
  - `get_path_with_place_names(path_nodes, ...)`: helper to map a node sequence into a human-readable route of place names (limited by a maximum number of places displayed).

- **`algorithms/ucs.py`**: Uniform Cost Search implementation.
  - `search(start, goal)`: runs UCS and returns `(path_nodes, total_distance)` for the optimal path. It records `explored_edges` (edges popped/visited in the search) and `blocked_roads` seen along candidate edges.
  - `search_k(start, goal, k, exclude_paths=None)`: computes up to `k` alternative routes. Implementation details:
    - Builds a temporary directed graph of non-blocked edges with a single weight per u→v equal to the shortest edge attribute among multi-edges.
    - If `exclude_paths` are provided, their edges are removed from the temporary graph before computing alternatives so those exact routes are avoided.
    - Iteratively finds the shortest path in the temporary graph, records it, removes its edges, and repeats to produce the next alternative. This ensures the first (primary) path remains preferred when desired.


  

- **`algorithms/astar.py`**: A* search implementation.
  - `search(start, goal)`: standard A* using a heuristic that prefers geographic haversine distance when lat/lon is available and falls back to projected Euclidean distance otherwise.
  - `search_k(start, goal, k, exclude_paths=None)`: works like UCS's `search_k` (same iterative edge-removal approach to produce alternatives).

- **`algorithms/dfs.py`**: Depth-First Search (DFS) implementation with depth/places limiting.
  - DFS is implemented to explore paths but imposes a constraint: when a route traverses more than a certain number of uniquely-mapped "places" it stops expanding that branch.
  - Default behavior in the GUI uses `max_places=7`: if along a path the number of places visited reaches 7, DFS will not go deeper from that path. This keeps DFS from exploring extremely long, irrelevant routes and mirrors the UI requirement to show a concise sequence of places.
  - DFS returns `(path_nodes, total_cost)` or `(None, None)` if no path is found.

- **`visualization/visualize.py`**: Map generation and drawing (folium + branca template for legend).
  - `MapVisualizer` accepts the lat/lon graph for accurate mapping of node IDs to coordinates.
  - `create_map(path, explored_edges, blocked_edges, ...)` draws the following layers on the folium map:
    - Optimal route (green polyline)
    - Explored edges (red polylines) — edges the search algorithm expanded/considered (useful for debugging and algorithm comparison)
    - Blocked roads (purple polylines) — edges known to be blocked, aggregated from algorithm-discovered blocked roads and global generated blocked edges
    - Alternate route(s) (blue polyline for the 2nd-best)
  - Legend: a small HTML template explains the colors. The 3rd alternative was deliberately removed; only one alternate (2nd-best) is shown by default.


**What the Results UI Fields Mean**
- **Mapped Start / Goal -> node**: shows the resolved graph node id and its `(lat, lon)` coordinates used by the visualization.
- **Algorithm**: which algorithm you chose (`UCS`, `A*`, or `DFS`).
- **Path: N nodes**: the number of graph nodes in the returned path (not the number of human-place names). Depending on the graph density, many nodes may represent small straight-line segments.
- **Route: place1 -> place2 -> ...**: a condensed, human-friendly list of places along the returned route, limited by `max_places` (defaults to 7 in the UI display).
- **Distance: X.XX km**: total path length returned by the algorithm converted to kilometers.
- **Explored edges: M**: how many edges the algorithm explored (useful to compare the search effort between algorithms). These edges are drawn in red on the map.
- **Blocked roads encountered: K (global blocked total: T)**: number of blocked edges the algorithm ran into during search (K) and the number of globally-generated blocked edges (T). Blocked edges are shown in purple on the map.


**Algorithm Details & Rationale**
- UCS (Uniform Cost Search):
  - Finds the least-cost path when all edge weights are non-negative.
  - Implemented with a priority queue (cost-so-far ordering). Records explored edges for visualization.
  - Great when you want the true minimum-cost path by the cost function used (typically length).

- A* (A-Star):
  - Uses a heuristic to speed up search: haversine/geographic distance or projected Euclidean distance where appropriate.
  - When the heuristic is admissible, A* returns optimal paths while typically exploring far fewer nodes than UCS.

- DFS (Depth-First Search) with a `max_places` limit:
  - DFS is not guaranteed to find the shortest path; it is used here for comparison and exploration behavior.
  - To keep DFS practical and to meet UI constraints, the implementation stops expanding a branch when the number of unique places along that branch reaches 7. This avoids very long, unreadable paths and controls performance.

- Alternatives generation (why the 2nd-best path is useful):
  - Real-world roads may be blocked unexpectedly. Showing a second-best path helps the user quickly switch to a reasonable route if the first becomes unusable.
  - The implementation uses a conservative approach: after computing the primary path, the alternative generation builds a temporary graph of non-blocked edges and removes edges of already-found paths when computing subsequent alternatives. This ensures alternative routes are genuinely alternative and do not just replicate the primary route.


**Constraints & How They Are Handled**
- Start and goal map to the same node:
  - If the selected start and goal map to the same graph node (but the textual place names are different), the UI shows an informational message explaining the collision and suggests choosing different places or using an explicit node id or lat,lon coordinates.
  - Search still runs and will return an immediate trivial path of length 0.

- Unknown start or goal text input:
  - The program attempts three fallbacks: (1) direct place-name lookup, (2) integer node id parsing, and (3) `lat,lon` parsing with nearest-node lookup. If none match, the UI offers fuzzy suggestions using `difflib`.
  - If the user accepts a suggestion, the combobox input is updated automatically so the UI remains consistent.

- Blocked roads and why they exist in the simulation:
  - The project can generate random global blocked edges (`add_random_blocked_roads`) to simulate closures. These become part of the `global_blocked` set that the visualizer also draws.
  - Algorithms also discover blocked edges during exploration; these are combined with the global blocked set for display.
  - Alternatives generation explicitly excludes blocked edges when building candidate temporary graphs.

- DFS `max_places=7` behavior:
  - When creating human-readable routes, we limit the shown sequence of place names to 7 elements to avoid overly long strings.
  - The DFS algorithm also uses a `max_places` limit during expansion: once a branch reaches 7 unique mapped places, DFS will stop expanding further from that branch.

- Multiple Equally-Optimal Paths:

  - Situation: In some graphs there may be two or more different routes that have exactly the same total cost according to the cost function used (for example, identical total distance). This is common in grid-like road layouts or when alternative roads have the same length.
  - Current behavior: The search algorithms (`UCS` and `A*`) will return one optimal path. Which of the equally-optimal paths is returned depends on internal tie-breaking (order of node/edge expansion and iteration over edges). The `search_k` alternative-generation step may produce other equally-optimal paths as part of the alternatives, because it iteratively removes found paths and recomputes shortest paths on the remaining graph.
  - How the UI presents them: The program shows a single "optimal" route (green) and at least one alternate (blue) when available. If an alternate has the same total cost as the primary route, it will appear in the alternate list and can be inspected by the user.
  - Implementation notes:detecting equal-cost alternatives is straightforward: when `search_k` computes alternatives, compare each alternative's `total_distance` to the primary `total_distance` using a small epsilon (to account for floating-point differences). If they match, treat them as equal-cost options and either present them as alternates or trigger a tie-breaker policy. If you'd like, I can implement any of the above behaviors: "prompt user", "deterministic tie-breaker", or "auto-promote alternate when blocked". These are incremental changes—tell me which you prefer and I will implement it.


---


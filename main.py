
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import difflib

 
from data.osm_graph import OSMGraphManager
from algorithms.ucs import UniformCostSearch
from algorithms.astar import AStarSearch
from algorithms.dfs import DepthFirstSearch
from visualization.visualize import MapVisualizer


class PathFinderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Addis Ababa Path Finder")
        self.root.geometry("600x400")
        
        
        self.graph_manager = OSMGraphManager()
        self.G_proj = None
        self.G_latlon = None
        self.place_names = []
        
        self.blocked_edges = []
        
        self.loading = True
        self.setup_ui()
        self.load_graph_async()
        
    def setup_ui(self):
        """Setup the Tkinter user interface"""
        title_label = tk.Label(
            self.root, 
            text="Addis Ababa Path Finder", 
            font=("Arial", 18, "bold")
        )
        title_label.pack(pady=10)
        
        
        self.loading_label = tk.Label(
            self.root,
            text="Loading graph data...",
            font=("Arial", 12),
            fg="blue"
        )
        self.loading_label.pack(pady=5)
        
        
        main_frame = tk.Frame(self.root)
        main_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        
        algo_frame = tk.Frame(main_frame)
        algo_frame.pack(fill="x", pady=10)
        
        tk.Label(algo_frame, text="Algorithm:", font=("Arial", 11)).pack(side="left", padx=5)
        self.algorithm_var = tk.StringVar(value="UCS")
        algo_dropdown = ttk.Combobox(
            algo_frame,
            textvariable=self.algorithm_var,
            values=["UCS", "A*", "DFS"],
            state="readonly",
            width=20
        )
        algo_dropdown.pack(side="left", padx=5)
        
        
        start_frame = tk.Frame(main_frame)
        start_frame.pack(fill="x", pady=10)
        
        tk.Label(start_frame, text="Start Location:", font=("Arial", 11)).pack(side="left", padx=5)
        self.start_var = tk.StringVar()
        self.start_combo = ttk.Combobox(
            start_frame,
            textvariable=self.start_var,
            width=30
        )
        self.start_combo.pack(side="left", padx=5)
        self.start_combo.bind('<KeyRelease>', self.on_start_keyrelease)
        
        
        goal_frame = tk.Frame(main_frame)
        goal_frame.pack(fill="x", pady=10)
        
        tk.Label(goal_frame, text="Goal Location:", font=("Arial", 11)).pack(side="left", padx=5)
        self.goal_var = tk.StringVar()
        self.goal_combo = ttk.Combobox(
            goal_frame,
            textvariable=self.goal_var,
            width=30
        )
        self.goal_combo.pack(side="left", padx=5)
        self.goal_combo.bind('<KeyRelease>', self.on_goal_keyrelease)
        
        
        self.run_button = tk.Button(
            main_frame,
            text="Find Path",
            font=("Arial", 12, "bold"),
            bg="#4CAF50",
            fg="white",
            command=self.run_pathfinding,
            state="disabled"
        )
        self.run_button.pack(pady=20)
        
        
        results_frame = tk.LabelFrame(main_frame, text="Results", font=("Arial", 11))
        results_frame.pack(fill="both", expand=True, pady=10)
        
        self.result_text = tk.Text(results_frame, height=6, font=("Arial", 10))
        self.result_text.pack(fill="both", expand=True, padx=5, pady=5)
        
    def load_graph_async(self):
        """Load graph data in background thread"""
        def load():
            try:
                self.G_proj, self.G_latlon = self.graph_manager.load_or_download_graph()
                self.place_names = self.graph_manager.get_place_names()
                
                
                self.blocked_edges = self.graph_manager.add_random_blocked_roads(num_blocked=10)
                
                
                self.root.after(0, self.on_graph_loaded)
            except Exception as e:
                self.root.after(0, lambda: self.on_graph_error(str(e)))
        
        thread = threading.Thread(target=load, daemon=True)
        thread.start()
    
    def on_graph_loaded(self):
        """Called when graph loading completes"""
        self.loading = False
        self.loading_label.config(text="✓ Graph loaded successfully", fg="green")
        self.run_button.config(state="normal")
        
        
        self.start_combo['values'] = self.place_names
        self.goal_combo['values'] = self.place_names
        
        self.update_result("Ready! Select start and goal locations, then click 'Find Path'.")
    
    def on_graph_error(self, error_msg):
        """Called when graph loading fails"""
        self.loading_label.config(text="✗ Error loading graph", fg="red")
        self.update_result(f"Error: {error_msg}")
        messagebox.showerror("Error", f"Failed to load graph:\n{error_msg}")
    
    def on_start_keyrelease(self, event):
        """Autocomplete for start location"""
        self.autocomplete(self.start_combo, self.start_var)
    
    def on_goal_keyrelease(self, event):
        """Autocomplete for goal location"""
        self.autocomplete(self.goal_combo, self.goal_var)
    
    def autocomplete(self, combobox, textvariable):
        """Simple autocomplete implementation"""
        if self.loading or not self.place_names:
            return
        
        typed = textvariable.get().lower()
        if typed == '':
            combobox['values'] = self.place_names
            return
        
        
        matches = [place for place in self.place_names if typed in place.lower()]
        combobox['values'] = matches
    
    def update_result(self, message):
        """Update result text box"""
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(1.0, message)
    
    def run_pathfinding(self):
        """Execute the selected pathfinding algorithm"""
        if self.loading:
            messagebox.showwarning("Wait", "Graph is still loading...")
            return
        
        
        algorithm = self.algorithm_var.get()
        start_place = self.start_var.get().strip()
        goal_place = self.goal_var.get().strip()
        
        
        if not start_place or not goal_place:
            messagebox.showwarning("Input Error", "Please select both start and goal locations.")
            return
        
        
        start_node = self.graph_manager.get_node_from_place(start_place)
        goal_node = self.graph_manager.get_node_from_place(goal_place)

        
        def _try_parse_node_or_coords(value):
            
            if value in self.graph_manager.place_to_node:
                return self.graph_manager.get_node_from_place(value)

            
            try:
                nid = int(value)
                G = self.graph_manager.get_projected_graph()
                if nid in G.nodes:
                    return nid
            except Exception:
                pass

            
            if ',' in value:
                parts = value.split(',')
                try:
                    lat = float(parts[0].strip())
                    lon = float(parts[1].strip())
                    return self.graph_manager.find_nearest_node(lat, lon)
                except Exception:
                    pass

            return None

        if start_node is None:
            start_node = _try_parse_node_or_coords(start_place)

        if goal_node is None:
            goal_node = _try_parse_node_or_coords(goal_place)

        def _suggest_and_apply(value, which):
            if not value:
                return None
            lower_names = [p.lower() for p in self.place_names]
            matches = difflib.get_close_matches(value.lower(), lower_names, n=3, cutoff=0.5)
            for m in matches:
                try:
                    idx = lower_names.index(m)
                    suggestion = self.place_names[idx]
                except ValueError:
                    continue
                ask = messagebox.askyesno("Did you mean...", f"Did you mean '{suggestion}' for the {which} location?\nClick Yes to use this suggestion.")
                if ask:
                    return self.graph_manager.get_node_from_place(suggestion), suggestion
            return None

        if start_node is None:
            s_suggestion = _suggest_and_apply(start_place, 'start')
            if s_suggestion:
                start_node, start_place = s_suggestion
                try:
                    self.start_var.set(start_place)
                except Exception:
                    pass

        if goal_node is None:
            g_suggestion = _suggest_and_apply(goal_place, 'goal')
            if g_suggestion:
                goal_node, goal_place = g_suggestion
                try:
                    self.goal_var.set(goal_place)
                except Exception:
                    pass

        if start_node is None or goal_node is None:
            messagebox.showwarning("Input Error", "Invalid location selected or could not map input to a node. Please choose from the dropdown or provide a valid node id or lat,lon pair.")
            return

        
        s_lat, s_lon = self.graph_manager.get_node_coordinates(start_node)
        g_lat, g_lon = self.graph_manager.get_node_coordinates(goal_node)
        self.update_result(f"Mapped Start -> node {start_node} (lat: {s_lat}, lon: {s_lon})\nMapped Goal  -> node {goal_node} (lat: {g_lat}, lon: {g_lon})\n\nRunning {algorithm}...\nPlease wait...")

        
        if start_node == goal_node and start_place != goal_place:
            messagebox.showinfo("Note", "Start and goal resolved to the same graph node — this can happen when your selected places are geographically identical or very close. Try a different place or pass a lat,lon pair or node id.")
        self.run_button.config(state="disabled")
        
        
        def run():
            try:
                result = self.execute_algorithm(algorithm, start_node, goal_node, start_place, goal_place)
                self.root.after(0, lambda: self.on_algorithm_complete(result))
            except Exception as e:
                self.root.after(0, lambda: self.on_algorithm_error(str(e)))
        
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
    
    def execute_algorithm(self, algorithm, start_node, goal_node, start_place, goal_place):
        """Execute the selected algorithm (uses node IDs internally)"""
        alt_paths = []
        if algorithm == "UCS":
            searcher = UniformCostSearch(self.G_proj)
            path, distance = searcher.search(start_node, goal_node)
            explored = searcher.get_explored_edges()
            blocked = searcher.get_blocked_roads()
            # exclude the already-found primary path so alternatives are truly alternative
            if path:
                alt_paths = searcher.search_k(start_node, goal_node, k=3, exclude_paths=[path])
            else:
                alt_paths = searcher.search_k(start_node, goal_node, k=3)
        elif algorithm == "A*":
            searcher = AStarSearch(self.G_proj)
            path, distance = searcher.search(start_node, goal_node)
            explored = searcher.get_explored_edges()
            blocked = searcher.get_blocked_roads()
            if path:
                alt_paths = searcher.search_k(start_node, goal_node, k=3, exclude_paths=[path])
            else:
                alt_paths = searcher.search_k(start_node, goal_node, k=3)
        elif algorithm == "DFS":
            searcher = DepthFirstSearch(self.G_proj, node_to_place=self.graph_manager.node_to_place, max_places=7)
            path, distance = searcher.search(start_node, goal_node)
            explored = searcher.get_explored_edges()
            blocked = searcher.get_blocked_roads()
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        
        return {
            'path': path,
            'distance': distance,
            'explored': explored,
            'blocked': blocked,
            'alt_paths': alt_paths,
            'start_node': start_node,
            'goal_node': goal_node,
            'start_place': start_place,
            'goal_place': goal_place,
            'algorithm': algorithm
        }
    
    def on_algorithm_complete(self, result):
        """Called when algorithm completes"""
        self.run_button.config(state="normal")
        
        path = result['path']
        distance = result['distance']
        explored = result['explored']
        blocked = result['blocked']
        global_blocked = getattr(self, 'blocked_edges', []) or []
        
        try:
            combined_blocked_set = set(tuple(b) for b in blocked) | set(tuple(b) for b in global_blocked)
        except Exception:
            combined_blocked_set = set()
        combined_blocked = [tuple(x) for x in combined_blocked_set]
        start_node = result['start_node']
        goal_node = result['goal_node']
        start_place = result['start_place']
        goal_place = result['goal_place']
        algorithm = result['algorithm']
        
        if path is None:
            self.update_result(f"No path found from {start_place} to {goal_place}.")
            messagebox.showinfo("No Path", "No path exists between the selected locations.")
            return
        
        
        distance_km = distance / 1000.0
        
        
        path_places = self.graph_manager.get_path_with_place_names(path, start_place=start_place, goal_place=goal_place, max_places=7)
        
        
        result_msg = f"Algorithm: {algorithm}\n"
        result_msg += f"From: {start_place}\n"
        result_msg += f"To: {goal_place}\n"
        result_msg += f"Path: {len(path)} nodes\n"
        
        
        if path_places and len(path_places) > 0:
            
            result_msg += f"\nRoute: {' -> '.join(path_places)}\n"
        
        result_msg += f"\nDistance: {distance_km:.2f} km\n"
        result_msg += f"Explored edges: {len(explored)}\n"
        global_blocked = getattr(self, 'blocked_edges', []) or []
        result_msg += f"Blocked roads encountered: {len(blocked)} (global blocked total: {len(global_blocked)})\n"
        result_msg += f"\nOpening map..."
        self.update_result(result_msg)
        
        
        visualizer = MapVisualizer(self.G_latlon)
        alt_paths = result.get('alt_paths', None)

        map_obj = visualizer.create_map(
            path, explored, combined_blocked, start_node, goal_node, distance_km,
            start_name=start_place, goal_name=goal_place, alt_paths=alt_paths
        )
        visualizer.save_and_open(map_obj)
        
        self.update_result(result_msg.replace("Opening map...", "Map opened in browser!"))
    
    def on_algorithm_error(self, error_msg):
        """Called when algorithm fails"""
        self.run_button.config(state="normal")
        
        if "not yet implemented" in error_msg.lower():
            self.update_result(f"Error: {error_msg}")
            messagebox.showinfo("Not Implemented", error_msg)
        else:
            self.update_result(f"Error: {error_msg}")
            messagebox.showerror("Error", f"Algorithm failed:\n{error_msg}")


def main():
    root = tk.Tk()
    app = PathFinderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
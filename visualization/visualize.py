

import folium
import webbrowser
import os


class MapVisualizer:
    def __init__(self, graph_latlon):
        self.graph = graph_latlon

    def create_map(self, path, explored_edges, blocked_roads, start, goal, total_distance,
                   start_name=None, goal_name=None, alt_paths=None):
        
        start_lat = self.graph.nodes[start]['y']
        start_lon = self.graph.nodes[start]['x']

        m = folium.Map(
            location=[start_lat, start_lon],
            zoom_start=13,
            tiles='OpenStreetMap'
        )

        if explored_edges:
            for u, v in explored_edges:
                if u in self.graph.nodes and v in self.graph.nodes:
                    u_lat, u_lon = self.graph.nodes[u]['y'], self.graph.nodes[u]['x']
                    v_lat, v_lon = self.graph.nodes[v]['y'], self.graph.nodes[v]['x']

                    folium.PolyLine(
                        locations=[(u_lat, u_lon), (v_lat, v_lon)],
                        color='red',
                        weight=2,
                        opacity=0.4,
                        tooltip='Explored edge'
                    ).add_to(m)

        if blocked_roads:
            for u, v in blocked_roads:
                if u in self.graph.nodes and v in self.graph.nodes:
                    u_lat, u_lon = self.graph.nodes[u]['y'], self.graph.nodes[u]['x']
                    v_lat, v_lon = self.graph.nodes[v]['y'], self.graph.nodes[v]['x']

                    folium.PolyLine(
                        locations=[(u_lat, u_lon), (v_lat, v_lon)],
                        color='purple',
                        weight=4,
                        opacity=0.7,
                        tooltip='Blocked road'
                    ).add_to(m)

        if path and len(path) > 1:
            path_coords = []
            for node in path:
                if node in self.graph.nodes:
                    lat = self.graph.nodes[node]['y']
                    lon = self.graph.nodes[node]['x']
                    path_coords.append((lat, lon))

            folium.PolyLine(
                locations=path_coords,
                color='green',
                weight=5,
                opacity=0.8,
                tooltip=f'Optimal path: {total_distance:.2f} km'
            ).add_to(m)

            if len(path_coords) >= 2:
                mid_idx = len(path_coords) // 2
                mid_lat, mid_lon = path_coords[mid_idx]

                folium.Marker(
                    location=[mid_lat, mid_lon],
                    popup=f'<b>Distance:</b> {total_distance:.2f} km',
                    icon=folium.Icon(color='blue', icon='info-sign')
                ).add_to(m)

        if alt_paths and len(alt_paths) >= 1:
            ppath, pdist = alt_paths[0]
            p_coords = []
            for node in ppath:
                if node in self.graph.nodes:
                    p_coords.append((self.graph.nodes[node]['y'], self.graph.nodes[node]['x']))
            if p_coords:
                folium.PolyLine(
                    locations=p_coords,
                    color='blue',
                    weight=4,
                    opacity=0.7,
                    tooltip=f'Alternative (2nd best)'
                ).add_to(m)

        try:
            from branca.element import Template, MacroElement

            template = """
            {% macro html(this, kwargs) %}
            <div style="position: fixed; bottom: 50px; left: 10px; width:180px; z-index:9999; font-size:14px;">
              <b>Legend</b><br/>
              <div style="display:flex;align-items:center;"><div style="background:green;width:18px;height:8px;margin-right:6px"></div>Optimal</div>
              <div style="display:flex;align-items:center;"><div style="background:blue;width:18px;height:8px;margin-right:6px"></div>2nd best</div>
              <div style="display:flex;align-items:center;"><div style="background:red;width:18px;height:8px;margin-right:6px"></div>Explored</div>
              <div style="display:flex;align-items:center;"><div style="background:purple;width:18px;height:8px;margin-right:6px"></div>Blocked</div>
            </div>
            {% endmacro %}
            """
            macro = MacroElement()
            macro._template = Template(template)
            m.get_root().add_child(macro)
        except Exception:
            pass

        start_lat = self.graph.nodes[start]['y']
        start_lon = self.graph.nodes[start]['x']
        start_popup = f'<b>Start</b><br>Node: {start}'
        if start_name:
            start_popup = f'<b>Start</b><br>{start_name}<br>Node: {start}'
        start_popup += f'<br>Lat: {start_lat:.6f}, Lon: {start_lon:.6f}'

        folium.Marker(
            location=[start_lat, start_lon],
            popup=start_popup,
            icon=folium.Icon(color='green', icon='play')
        ).add_to(m)

        goal_lat = self.graph.nodes[goal]['y']
        goal_lon = self.graph.nodes[goal]['x']
        goal_popup = f'<b>Goal</b><br>Node: {goal}'
        if goal_name:
            goal_popup = f'<b>Goal</b><br>{goal_name}<br>Node: {goal}'
        goal_popup += f'<br>Lat: {goal_lat:.6f}, Lon: {goal_lon:.6f}'

        folium.Marker(
            location=[goal_lat, goal_lon],
            popup=goal_popup,
            icon=folium.Icon(color='red', icon='stop')
        ).add_to(m)

        return m

    def save_and_open(self, map_obj, filename='map.html'):
        """Save map to HTML and open in browser"""
        map_obj.save(filename)
        print(f"Map saved to {filename}")

        abs_path = os.path.abspath(filename)
        webbrowser.open('file://' + abs_path)

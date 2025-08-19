# src/ui/main_window.py
import os
import uuid
from PySide6.QtWidgets import (QMainWindow, QVBoxLayout, QWidget, QPushButton, 
                               QHBoxLayout, QDockWidget, QCheckBox, QMessageBox)
from PySide6.QtCore import Qt, QUrl, QObject, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebChannel import QWebChannel
import folium

# Importamos todas nuestras herramientas y diálogos
from src.data.data_manager import load_rentals, save_rentals
from src.ui.add_rental_dialog import AddRentalDialog
from src.utils.osm_fetcher import fetch_osm_data
from src.data.user_config import load_config
from src.utils.route_calculator import get_route

class Bridge(QObject):
    """
    Este objeto actúa como un puente, exponiendo funciones de Python
    al entorno de JavaScript de la página web del mapa.
    """
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window

    @Slot(str)
    def on_edit_clicked(self, uuid): self.main_window.handle_edit_rental(uuid)
    
    @Slot(str)
    def on_delete_clicked(self, uuid): self.main_window.handle_delete_rental(uuid)
    
    @Slot(str)
    def on_open_link_clicked(self, url):
        if url and url != '#': QDesktopServices.openUrl(QUrl(url))
    
    @Slot(str, str)
    def on_route_clicked(self, uuid, profile):
        self.main_window.handle_route_request(uuid, profile)

class MainWindow(QMainWindow):
    def __init__(self, poi_name, poi_coords, server_url, server_dir):
        super().__init__()
        # --- Inicialización de Atributos ---
        self.poi_name = poi_name
        self.poi_coords = poi_coords
        self.rentals = load_rentals()
        self.server_url = server_url
        self.server_dir = server_dir
        self.map_filename = "mapa.html"
        self.temp_map_file = os.path.join(self.server_dir, self.map_filename)
        self.user_config = load_config()
        self.current_route = None
        self.last_open_popup_uuid = None

        self.setWindowTitle("Geo-Planner v1.0")
        self.setGeometry(100, 100, 1280, 800)
        
        self.setup_ui()
        self.refresh_map()

    def setup_ui(self):
        """Configura todos los elementos de la interfaz de usuario."""
        self.browser = QWebEngineView()
        self.setCentralWidget(self.browser)
        
        # Configuración del puente de comunicación Python <-> JavaScript
        self.channel = QWebChannel(self.browser.page())
        self.bridge = Bridge(self)
        self.channel.registerObject("bridge", self.bridge)
        self.browser.page().setWebChannel(self.channel)
        
        # --- Panel Lateral de Capas ---
        self.layers_dock = QDockWidget("Capas de Datos", self)
        self.layers_dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        layers_widget = QWidget()
        self.layers_layout = QVBoxLayout(layers_widget)
        self.layers_layout.setAlignment(Qt.AlignTop)
        
        # Definimos y creamos todas las casillas de verificación
        checkboxes_defs = {
            'hospitals': ("Hospitales y Clínicas", 'hospitals_checkbox'),
            'schools': ("Escuelas", 'schools_checkbox'),
            'parks': ("Parques", 'parks_checkbox'),
            'subway': ("Estaciones de Metro", 'subway_checkbox'),
            'train': ("Estaciones de Tren", 'train_checkbox'),
        }
        for key, (text, attr) in checkboxes_defs.items():
            checkbox = QCheckBox(text)
            checkbox.stateChanged.connect(self.refresh_map)
            self.layers_layout.addWidget(checkbox)
            setattr(self, attr, checkbox) # Crea self.hospitals_checkbox, etc.
        
        self.layers_dock.setWidget(layers_widget)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.layers_dock)
        
        # --- Barra Inferior de Acciones ---
        actions_dock = QDockWidget("Acciones", self)
        actions_dock.setTitleBarWidget(QWidget())
        actions_widget = QWidget()
        actions_layout = QHBoxLayout(actions_widget)
        self.add_rental_button = QPushButton("✚ Añadir Alquiler")
        self.add_rental_button.clicked.connect(self.open_add_rental_dialog)
        actions_layout.addWidget(self.add_rental_button)
        actions_layout.addStretch()
        actions_dock.setWidget(actions_widget)
        self.addDockWidget(Qt.BottomDockWidgetArea, actions_dock)

        # --- Barra de Menú ---
        menu_bar = self.menuBar()
        view_menu = menu_bar.addMenu("Ver")
        # Añadimos la acción para poder ocultar/mostrar el panel de capas
        view_menu.addAction(self.layers_dock.toggleViewAction())

    def handle_route_request(self, rental_uuid, profile):
        """Gestiona la petición de cálculo de ruta desde un marcador."""
        self.last_open_popup_uuid = rental_uuid # Recordamos qué popup reabrir
        rental = next((r for r in self.rentals if r.get('uuid') == rental_uuid), None)
        if not rental: 
            self.last_open_popup_uuid = None
            return

        api_key = self.user_config.get("ors_api_key")
        if not api_key:
            QMessageBox.warning(self, "Clave de API no configurada", "Por favor, reinicia la aplicación y añade tu clave de API de Openrouteservice en la ventana de configuración inicial.")
            self.last_open_popup_uuid = None
            return

        route_data = get_route((rental['lat'], rental['lon']), self.poi_coords, api_key, profile)
        
        if route_data:
            route_data['rental_uuid'] = rental_uuid
            self.current_route = route_data
        else:
            self.current_route = None
            self.last_open_popup_uuid = None
            QMessageBox.warning(self, "Ruta no encontrada", "No se pudo calcular una ruta. Revisa tu clave de API, tu conexión a internet o la disponibilidad de la ruta para ese perfil.")
        
        self.refresh_map()

    def refresh_map(self):
        """Redibuja el mapa completo, incluyendo todos los marcadores y capas."""
        m = folium.Map(location=self.poi_coords, zoom_start=14)
        bbox = (self.poi_coords[0] - 0.05, self.poi_coords[1] - 0.05, self.poi_coords[0] + 0.05, self.poi_coords[1] + 0.05)
        
        # Marcador del punto principal
        folium.Marker(location=self.poi_coords, popup=f"<b>{self.poi_name}</b>", tooltip=self.poi_name, icon=folium.Icon(color='red', icon='graduation-cap', prefix='fa')).add_to(m)
        
        # Marcadores de alquileres
        for i, rental in enumerate(self.rentals):
            if 'uuid' not in rental or not rental['uuid']: self.rentals[i]['uuid'] = str(uuid.uuid4())
            link = rental.get('link', '#')
            
            popup_html = f"""<div style="width: 200px; text-align: center;"><h4>{rental['name']}</h4><b>Precio:</b> {rental.get('price', 'N/A')}<br>"""
            
            if self.current_route and self.current_route.get('rental_uuid') == rental['uuid']:
                distance, duration, profile = self.current_route['distance_km'], self.current_route['duration_min'], self.current_route['profile_display']
                popup_html += f"""<div style="background-color:#f0f8ff; border-radius:5px; padding:5px; margin-top:5px; text-align:left;"><b>Ruta ({profile}):</b><br>&nbsp;&nbsp;Distancia: {distance} km<br>&nbsp;&nbsp;Duración: {duration} min</div>"""

            popup_html += f"""<hr style="margin: 5px 0;"><b>Rutas a {self.poi_name}:</b><br><button onclick="bridge.on_route_clicked('{rental['uuid']}', 'foot-walking')">🚶 A Pie</button> <button onclick="bridge.on_route_clicked('{rental['uuid']}', 'cycling-road')">🚲 Bici</button> <button onclick="bridge.on_route_clicked('{rental['uuid']}', 'driving-car')">🚗 Coche</button><hr style="margin: 5px 0;"><button onclick="bridge.on_edit_clicked('{rental['uuid']}')">Editar</button> <button onclick="bridge.on_delete_clicked('{rental['uuid']}')">Borrar</button><br><button onclick="bridge.on_open_link_clicked('{link}')">Ver anuncio</button></div>"""
            folium.Marker(location=[rental['lat'], rental['lon']], popup=popup_html, tooltip=folium.Tooltip(rental['name'], permanent=True), icon=folium.Icon(color=rental.get('color', 'blue'), icon='home', prefix='fa')).add_to(m)

        # Dibujar la ruta si existe
        if self.current_route:
            folium.PolyLine(self.current_route['path'], color="blue", weight=5, opacity=0.7).add_to(m)
        
        # Lógica para dibujar las capas de datos de OSM
        subway_stations = []
        if self.subway_checkbox.isChecked():
            subway_stations = fetch_osm_data({"railway": "station", "station": "subway"}, bbox)
            for station in subway_stations: folium.Marker(location=[station['lat'], station['lon']], tooltip=station['name'], icon=folium.Icon(color='darkblue', icon='m', prefix='fa')).add_to(m)
        if self.train_checkbox.isChecked():
            all_stations = fetch_osm_data({"railway": "station"}, bbox)
            subway_locations = {(s['lat'], s['lon']) for s in subway_stations}
            train_only_stations = [s for s in all_stations if (s['lat'], s['lon']) not in subway_locations]
            for station in train_only_stations: folium.Marker(location=[station['lat'], station['lon']], tooltip=station['name'], icon=folium.Icon(color='darkred', icon='train', prefix='fa')).add_to(m)
        if self.hospitals_checkbox.isChecked():
            places = fetch_osm_data({"amenity": "hospital"}, bbox) + fetch_osm_data({"amenity": "clinic"}, bbox)
            for place in places: folium.Marker(location=[place['lat'], place['lon']], tooltip=place['name'], icon=folium.Icon(color='red', icon='kit-medical', prefix='fa')).add_to(m)
        if self.schools_checkbox.isChecked():
            places = fetch_osm_data({"amenity": "school"}, bbox)
            for place in places: folium.Marker(location=[place['lat'], place['lon']], tooltip=place['name'], icon=folium.Icon(color='orange', icon='school', prefix='fa')).add_to(m)
        if self.parks_checkbox.isChecked():
            places = fetch_osm_data({"leisure": "park"}, bbox)
            for place in places: folium.Marker(location=[place['lat'], place['lon']], tooltip=place['name'], icon=folium.Icon(color='green', icon='tree', prefix='fa')).add_to(m)

        # Inyectar los scripts necesarios en el HTML del mapa
        bridge_script = """<script src="qrc:///qtwebchannel/qwebchannel.js"></script><script>var bridge; new QWebChannel(qt.webChannelTransport, function(channel) { bridge = channel.objects.bridge; });</script>"""
        m.get_root().header.add_child(folium.Element(bridge_script))
        
        m.save(self.temp_map_file)
        self.browser.setUrl(QUrl(f"{self.server_url}/{self.map_filename}"))

    def handle_edit_rental(self, rental_uuid):
        rental_to_edit = next((r for r in self.rentals if r.get('uuid') == rental_uuid), None)
        if not rental_to_edit: return
        dialog = AddRentalDialog(self)
        dialog.set_data(rental_to_edit)
        if dialog.exec():
            updated_data = dialog.get_data()
            if updated_data:
                if 'lat' not in updated_data:
                    updated_data.update({'lat': rental_to_edit.get('lat'), 'lon': rental_to_edit.get('lon'), 'address': rental_to_edit.get('address', '')})
                try:
                    index = self.rentals.index(rental_to_edit)
                    self.rentals[index] = updated_data
                    save_rentals(self.rentals)
                    self.refresh_map()
                except ValueError: pass

    def handle_delete_rental(self, rental_uuid):
        rental_to_delete = next((r for r in self.rentals if r.get('uuid') == rental_uuid), None)
        if not rental_to_delete: return
        reply = QMessageBox.question(self, 'Confirmar Borrado', f"¿Estás seguro de que quieres borrar '{rental_to_delete['name']}'?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.rentals.remove(rental_to_delete)
            save_rentals(self.rentals)
            self.refresh_map()

    def open_add_rental_dialog(self):
        dialog = AddRentalDialog(self)
        if dialog.exec():
            new_rental_data = dialog.get_data()
            if new_rental_data:
                self.rentals.append(new_rental_data)
                save_rentals(self.rentals)
                self.refresh_map()

    def closeEvent(self, event):
        # Limpieza de archivos temporales
        if os.path.exists(self.temp_map_file):
            try:
                os.remove(self.temp_map_file)
            except OSError as e:
                print(f"Error al eliminar el archivo temporal: {e}")
        event.accept()
# src/ui/setup_dialog.py
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLineEdit, QDialogButtonBox, 
                               QLabel, QFormLayout, QMessageBox, QTabWidget, QWidget)
from PySide6.QtCore import Qt
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderUnavailable
from src.data.user_config import load_config, save_config

class SetupDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuración Inicial")
        self.setModal(True)
        self.setMinimumWidth(450)

        # Cargar la configuración existente para rellenar los campos
        self.current_config = load_config()
        self.layout = QVBoxLayout(self)
        
        # --- Pestañas para la selección del punto de interés ---
        self.tabs = QTabWidget()
        
        self.address_tab = QWidget()
        address_layout = QFormLayout(self.address_tab)
        self.poi_name_address = QLineEdit("Kyoto Institute of Technology")
        self.address_input = QLineEdit("Kyoto Institute of Technology, Kyoto, Japan")
        self.address_input.setPlaceholderText("Ej: 'Gion, Kyoto' o la dirección completa")
        address_layout.addRow(QLabel("Nombre del Punto Principal:"), self.poi_name_address)
        address_layout.addRow(QLabel("Dirección / Lugar:"), self.address_input)
        
        self.manual_tab = QWidget()
        manual_layout = QFormLayout(self.manual_tab)
        self.poi_name_manual = QLineEdit("Kyoto Tower")
        self.lat_input = QLineEdit("34.9875")
        self.lon_input = QLineEdit("135.7593")
        manual_layout.addRow(QLabel("Nombre del Punto Principal:"), self.poi_name_manual)
        manual_layout.addRow(QLabel("Latitud:"), self.lat_input)
        manual_layout.addRow(QLabel("Longitud:"), self.lon_input)
        
        self.tabs.addTab(self.address_tab, "Por Dirección / Nombre")
        self.tabs.addTab(self.manual_tab, "Por Coordenadas (Manual)")
        self.layout.addWidget(self.tabs)

        # --- Campo de la Clave de API (siempre visible) ---
        api_layout = QFormLayout()
        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("Pega tu clave de Openrouteservice aquí")
        self.api_key_input.setText(self.current_config.get("ors_api_key", ""))
        api_layout.addRow(QLabel("Clave API de Rutas (ORS):"), self.api_key_input)
        self.layout.addLayout(api_layout)

        # --- Enlaces de Ayuda ---
        self.get_api_key_label = QLabel(
            '<a href="https://openrouteservice.org/dev-hub/">Obtén tu clave de API gratuita aquí</a>'
        )
        self.get_api_key_label.setOpenExternalLinks(True)
        self.get_api_key_label.setAlignment(Qt.AlignCenter)
        
        self.donate_label = QLabel(
            'Geo-Planner usa datos de Openrouteservice. <a href="https://openrouteservice.org/donations/">Considera apoyar su trabajo.</a>'
        )
        self.donate_label.setOpenExternalLinks(True)
        self.donate_label.setAlignment(Qt.AlignCenter)

        self.layout.addWidget(self.get_api_key_label)
        self.layout.addWidget(self.donate_label)

        # --- Botones OK/Cancelar ---
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.layout.addWidget(self.button_box)

    def get_data(self):
        """Valida la entrada, guarda la clave de API y devuelve los datos del mapa."""
        # Primero, guardamos la clave de API introducida por el usuario
        api_key = self.api_key_input.text().strip()
        self.current_config["ors_api_key"] = api_key
        save_config(self.current_config)

        # Ahora, procesamos la pestaña activa para obtener los datos del mapa
        current_tab_index = self.tabs.currentIndex()
        
        try:
            if current_tab_index == 0: # Pestaña "Por Dirección / Nombre"
                poi_name = self.poi_name_address.text().strip()
                address = self.address_input.text().strip()
                if not all([poi_name, address]):
                    raise ValueError("El nombre y la dirección son requeridos.")
                
                geolocator = Nominatim(user_agent="geoplanner-app/1.7")
                location = geolocator.geocode(address, timeout=10)
                if not location:
                    raise ValueError(f"No se pudo encontrar la dirección: '{address}'.")
                
                coords = (location.latitude, location.longitude)
                return {"poi_name": poi_name, "poi_coords": coords}

            elif current_tab_index == 1: # Pestaña "Por Coordenadas"
                poi_name = self.poi_name_manual.text().strip()
                lat = float(self.lat_input.text().strip())
                lon = float(self.lon_input.text().strip())
                return {"poi_name": poi_name, "poi_coords": (lat, lon)}

        except (ValueError, TypeError) as e:
            # TypeError es por si float() recibe algo que no puede convertir
            QMessageBox.warning(self, "Entrada Inválida", str(e))
            return None
        except GeocoderUnavailable as e:
            QMessageBox.critical(self, "Error de Red", f"No se pudo conectar al servicio de geocodificación.\nError: {e}")
            return None
        except Exception as e:
            QMessageBox.critical(self, "Error Inesperado", f"Ocurrió un error: {e}")
            return None

    def accept(self):
        # Sobrescribimos 'accept' para que solo se cierre si get_data() es exitoso
        if self.get_data() is not None:
            super().accept()
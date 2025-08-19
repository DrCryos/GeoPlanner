# src/ui/add_rental_dialog.py
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLineEdit, QTextEdit, QDialogButtonBox, 
                               QLabel, QFormLayout, QMessageBox, QComboBox)
from geopy.geocoders import Nominatim
import uuid

class AddRentalDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Añadir / Editar Alquiler")
        self.setModal(True)
        self.setMinimumWidth(400)
        
        # Guardaremos el UUID del alquiler que se está editando
        self.editing_uuid = None

        # Diccionario para mapear nombres de colores a valores técnicos
        self.colors = {
            "Azul": "blue",
            "Verde": "green",
            "Rojo": "red",
            "Púrpura": "purple",
            "Naranja": "orange",
            "Gris": "gray"
        }

        self.layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        # --- Campos de entrada del formulario ---
        self.name_input = QLineEdit()
        self.location_input = QLineEdit()
        self.location_input.setPlaceholderText("Dejar en blanco si no se cambia la ubicación")
        self.price_input = QLineEdit()
        self.color_input = QComboBox()
        self.color_input.addItems(self.colors.keys())
        self.link_input = QLineEdit()
        self.notes_input = QTextEdit() # Campo de texto más grande para notas

        form_layout.addRow(QLabel("Nombre:"), self.name_input)
        form_layout.addRow(QLabel("Ubicación:"), self.location_input)
        form_layout.addRow(QLabel("Precio (mensual):"), self.price_input)
        form_layout.addRow(QLabel("Color del Marcador:"), self.color_input)
        form_layout.addRow(QLabel("Enlace al anuncio:"), self.link_input)
        form_layout.addRow(QLabel("Notas:"), self.notes_input)

        self.layout.addLayout(form_layout)

        # --- Botones de Guardar y Cancelar ---
        self.button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.layout.addWidget(self.button_box)

    def set_data(self, rental_data):
        """Rellena el formulario con los datos de un alquiler existente para editarlo."""
        self.editing_uuid = rental_data.get('uuid')
        self.name_input.setText(rental_data.get('name', ''))
        self.price_input.setText(rental_data.get('price', ''))
        self.link_input.setText(rental_data.get('link', ''))
        self.notes_input.setPlainText(rental_data.get('notes', ''))
        
        # Seleccionar el color correcto en el desplegable
        color_value = rental_data.get('color', 'blue')
        for name, value in self.colors.items():
            if value == color_value:
                self.color_input.setCurrentText(name)
                break

    def get_data(self):
        """Valida y devuelve los datos del formulario, ya sea para un nuevo alquiler o una edición."""
        name = self.name_input.text().strip()
        location_text = self.location_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Campo Requerido", "El nombre es obligatorio.")
            return None
        
        rental_data = {
            "uuid": self.editing_uuid if self.editing_uuid else str(uuid.uuid4()),
            "name": name,
            "price": self.price_input.text().strip(),
            "link": self.link_input.text().strip(),
            "notes": self.notes_input.toPlainText().strip(),
            "color": self.colors[self.color_input.currentText()]
        }

        # --- Lógica de Ubicación ---
        # Si se introduce una nueva ubicación, la buscamos.
        # Si se deja en blanco en modo de edición, significa que no queremos cambiarla.
        if location_text:
            try:
                geolocator = Nominatim(user_agent="geoplanner-app/1.7")
                location = geolocator.geocode(location_text, timeout=10)
                if not location:
                    QMessageBox.warning(self, "Ubicación no encontrada", f"No se pudo encontrar '{location_text}'.")
                    return None
                rental_data['lat'] = location.latitude
                rental_data['lon'] = location.longitude
                rental_data['address'] = location.address
            except Exception as e:
                QMessageBox.critical(self, "Error de Búsqueda", f"Ocurrió un error al buscar la ubicación: {e}")
                return None
        elif not self.editing_uuid:
            # Si es un alquiler NUEVO, la ubicación es obligatoria.
            QMessageBox.warning(self, "Campo Requerido", "La ubicación es obligatoria para un nuevo alquiler.")
            return None
            
        return rental_data

    def accept(self):
        # Solo cerramos el diálogo si los datos son válidos
        if self.get_data() is not None:
            super().accept()
# src/data/data_manager.py
import json
import os

# Definimos la ruta al archivo JSON de forma robusta
# Esto asegura que siempre encontremos el archivo, sin importar desde dónde se ejecute el script.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RENTALS_FILE = os.path.join(PROJECT_ROOT, 'src', 'data', 'rentals.json')

def load_rentals():
    """
    Carga la lista de alquileres desde el archivo JSON.
    Es seguro de usar: si el archivo no existe o está corrupto, devuelve una lista vacía.
    """
    if not os.path.exists(RENTALS_FILE):
        return [] # Si el archivo no existe, no hay nada que cargar.
    try:
        with open(RENTALS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Verificamos que el contenido del archivo sea una lista para evitar errores.
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, IOError):
        # Si el archivo está vacío, corrupto o hay un error de lectura,
        # devolvemos una lista vacía para no bloquear la aplicación.
        print("Advertencia: No se pudo cargar 'rentals.json'. Puede estar vacío o corrupto.")
        return []

def save_rentals(rentals_list):
    """
    Guarda la lista completa de alquileres en el archivo JSON.
    Sobrescribe el archivo con la nueva lista.
    """
    try:
        # Usamos 'w' para escribir (y sobrescribir) el archivo.
        # indent=4 hace que el archivo JSON sea legible para los humanos.
        # ensure_ascii=False permite guardar caracteres especiales (como los de Japón).
        with open(RENTALS_FILE, 'w', encoding='utf-8') as f:
            json.dump(rentals_list, f, indent=4, ensure_ascii=False)
        return True
    except IOError as e:
        print(f"Error crítico: No se pudo guardar en 'rentals.json': {e}")
        return False
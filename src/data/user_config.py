# src/data/user_config.py
import json
import os

# Definimos la ruta al archivo de configuración de forma robusta
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIG_FILE = os.path.join(PROJECT_ROOT, 'src', 'data', 'user_config.json')

def load_config():
    """
    Carga la configuración del usuario desde un archivo JSON.
    Si el archivo no existe o está corrupto, devuelve un diccionario vacío.
    """
    if not os.path.exists(CONFIG_FILE):
        return {}
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            # A diferencia de los alquileres, la configuración es un diccionario (objeto).
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, IOError):
        print("Advertencia: No se pudo cargar 'user_config.json'. Puede estar vacío o corrupto.")
        return {}

def save_config(config_data):
    """
    Guarda el diccionario de configuración del usuario en un archivo JSON.
    Sobrescribe el archivo con la nueva configuración.
    """
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=4)
        return True
    except IOError as e:
        print(f"Error crítico: No se pudo guardar en 'user_config.json': {e}")
        return False
# src/utils/route_calculator.py
import openrouteservice
from openrouteservice.exceptions import ApiError
import os
import json
import time

# --- Configuración del Módulo ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE_DIR = os.path.join(PROJECT_ROOT, 'cache')
CACHE_DURATION_SECONDS = 24 * 60 * 60  # El caché para las rutas también dura 1 día
os.makedirs(CACHE_DIR, exist_ok=True)


def get_route(start_coords: tuple, end_coords: tuple, api_key: str, profile: str):
    """
    Calcula una ruta entre dos puntos, usando un caché local para mejorar el rendimiento.
    """
    # Creamos un nombre de archivo único para esta ruta específica y su perfil.
    # Usamos 4 decimales para una buena precisión sin crear demasiados archivos.
    start_str = f"{start_coords[0]:.4f}_{start_coords[1]:.4f}"
    end_str = f"{end_coords[0]:.4f}_{end_coords[1]:.4f}"
    cache_filename = f"route_{start_str}_to_{end_str}_{profile}.json"
    cache_filepath = os.path.join(CACHE_DIR, cache_filename)

    # 1. Comprobar si existe un caché válido y reciente
    if os.path.exists(cache_filepath):
        try:
            with open(cache_filepath, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
            if time.time() - cached_data.get('timestamp', 0) < CACHE_DURATION_SECONDS:
                print(f"Cargando ruta '{profile}' desde el caché.")
                return cached_data.get('data')
        except (json.JSONDecodeError, KeyError):
             print(f"El archivo de caché de ruta está corrupto. Buscando de nuevo.")
    
    # 2. Si no hay caché válido, llamar a la API
    fresh_data = _fetch_route_from_api(start_coords, end_coords, api_key, profile)

    # 3. Guardar el nuevo resultado en el caché
    if fresh_data:
        try:
            with open(cache_filepath, 'w', encoding='utf-8') as f:
                json.dump({'timestamp': time.time(), 'data': fresh_data}, f)
            print(f"Guardando nueva ruta '{profile}' en el caché.")
        except IOError as e:
            print(f"Error al escribir en el archivo de caché de ruta: {e}")
    
    return fresh_data

def _fetch_route_from_api(start_coords, end_coords, api_key, profile):
    """Función interna que realiza la llamada real a la API de Openrouteservice."""
    if not api_key:
        print("Advertencia: No se ha proporcionado una clave de API de ORS. No se puede calcular la ruta.")
        return None
        
    client = openrouteservice.Client(key=api_key)
    # La API de ORS espera las coordenadas en formato (longitud, latitud)
    coords = ((start_coords[1], start_coords[0]), (end_coords[1], end_coords[0]))
    
    try:
        print(f"Calculando ruta '{profile}' desde {start_coords} a {end_coords}...")
        routes = client.directions(coordinates=coords, profile=profile)
        
        if not routes or 'routes' not in routes or not routes['routes']:
            print("La API no devolvió una ruta válida.")
            return None
        
        route = routes['routes'][0]
        summary = route['summary']
        
        # Convertimos la geometría de la ruta a formato (lat, lon) para Folium
        path = [(c[1], c[0]) for c in openrouteservice.convert.decode_polyline(route['geometry'])['coordinates']]
        
        # Mapeo de perfiles técnicos a nombres legibles
        profile_map = {'foot-walking': 'a pie', 'cycling-road': 'en bicicleta', 'driving-car': 'en coche'}
        
        distance_km = round(summary['distance'] / 1000, 2)
        duration_min = round(summary['duration'] / 60, 1)

        print(f"Ruta encontrada: {distance_km} km, {duration_min} min.")
        return {
            "path": path,
            "distance_km": distance_km,
            "duration_min": duration_min,
            "profile_display": profile_map.get(profile, profile)
        }
    except ApiError as e:
        print(f"Error de la API de Openrouteservice (¿clave inválida o ruta imposible?): {e}")
        return None
    except Exception as e:
        print(f"Ocurrió un error inesperado al calcular la ruta: {e}")
        return None
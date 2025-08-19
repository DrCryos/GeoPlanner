# src/utils/osm_fetcher.py
import requests
import json
import os
import time

# --- Configuración del Módulo ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE_DIR = os.path.join(PROJECT_ROOT, 'cache')
CACHE_DURATION_SECONDS = 24 * 60 * 60  # El caché para los puntos de interés dura 1 día
OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Nos aseguramos de que el directorio de caché exista al iniciar
os.makedirs(CACHE_DIR, exist_ok=True)

def fetch_osm_data(tags: dict, bbox: tuple) -> list:
    """
    Busca datos de OSM, usando un caché local para evitar llamadas innecesarias a la API.
    """
    # Creamos un nombre de archivo único para esta búsqueda específica
    # Ej: cache_amenity_hospital.json
    tag_key = list(tags.keys())[0]
    tag_value = tags[tag_key]
    cache_filename = f"cache_{tag_key}_{tag_value}.json"
    cache_filepath = os.path.join(CACHE_DIR, cache_filename)

    # 1. Comprobar si existe un caché válido y reciente
    if os.path.exists(cache_filepath):
        try:
            with open(cache_filepath, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
            
            age = time.time() - cached_data.get('timestamp', 0)
            if age < CACHE_DURATION_SECONDS:
                print(f"Cargando '{tag_value}' desde el caché (es reciente).")
                return cached_data.get('data', [])
            else:
                print(f"El caché para '{tag_value}' ha expirado. Buscando datos nuevos.")
        except (json.JSONDecodeError, KeyError):
            print(f"El archivo de caché para '{tag_value}' está corrupto. Buscando datos nuevos.")

    # 2. Si no hay caché válido, buscar en la API
    print(f"No hay caché para '{tag_value}'. Contactando a la API Overpass.")
    fresh_data = _fetch_from_api(tags, bbox)

    # 3. Guardar los datos nuevos en el caché para futuras peticiones
    if fresh_data:
        cache_content = {'timestamp': time.time(), 'data': fresh_data}
        try:
            with open(cache_filepath, 'w', encoding='utf-8') as f:
                json.dump(cache_content, f)
            print(f"Guardando datos nuevos para '{tag_value}' en el caché.")
        except IOError as e:
            print(f"Error al escribir en el archivo de caché: {e}")
    
    return fresh_data

def _fetch_from_api(tags: dict, bbox: tuple) -> list:
    """Función interna que realiza la llamada real a la API Overpass."""
    bbox_str = f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}"
    query_parts = []
    for key, value in tags.items():
        query_parts.append(f'node["{key}"="{value}"]({bbox_str});')
        query_parts.append(f'way["{key}"="{value}"]({bbox_str});')
        query_parts.append(f'relation["{key}"="{value}"]({bbox_str});')

    query = f"[out:json][timeout:25];({''.join(query_parts)});out center;"
    
    try:
        response = requests.post(OVERPASS_URL, data=query)
        response.raise_for_status()  # Lanza un error si la petición HTTP falla
        data = response.json()
        
        results = []
        for element in data.get('elements', []):
            if 'tags' in element and 'name' in element['tags']:
                lat = element.get('center', {}).get('lat') if 'center' in element else element.get('lat')
                lon = element.get('center', {}).get('lon') if 'center' in element else element.get('lon')
                if lat and lon:
                    results.append({'name': element['tags']['name'], 'lat': lat, 'lon': lon})
        print(f"Consulta a la API exitosa. Se encontraron {len(results)} resultados para '{tags}'.")
        return results
    except requests.RequestException as e:
        print(f"Error de red al contactar la API Overpass: {e}")
        return []
    except json.JSONDecodeError:
        print("Error al procesar la respuesta del servidor (JSON inválido).")
        return []
# mapa_app.py
import sys
import http.server
import socketserver
import threading
import os
from PySide6.QtWidgets import QApplication

# Importamos nuestras clases de la interfaz de usuario
from src.ui.main_window import MainWindow
from src.ui.setup_dialog import SetupDialog

# --- Configuración del Servidor Local ---
PORT = 7800 # Un puerto libre y poco común
# Creamos una carpeta 'temp_web' en la raíz del proyecto para los archivos del mapa
SERVER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'temp_web')
os.makedirs(SERVER_DIR, exist_ok=True)

class Handler(http.server.SimpleHTTPRequestHandler):
    """Un manejador simple para servir archivos desde nuestro directorio temporal."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=SERVER_DIR, **kwargs)

def run_server():
    """Función para ejecutar el servidor en un hilo separado."""
    # Usamos TCPServer para evitar problemas con la reutilización de direcciones
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"Iniciando servidor local en http://127.0.0.1:{PORT}")
        httpd.serve_forever()

if __name__ == "__main__":
    # --- Inicio de la Aplicación ---
    
    # 1. Iniciar el servidor web local en un hilo separado.
    #    Lo marcamos como 'daemon' para que se cierre automáticamente cuando la app principal termine.
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()

    # 2. Crear e iniciar la aplicación Qt.
    app = QApplication(sys.argv)
    
    # 3. Mostrar el diálogo de configuración inicial.
    setup_dialog = SetupDialog()
    
    # 4. Comprobar si el usuario aceptó la configuración.
    if setup_dialog.exec():
        config_data = setup_dialog.get_data()
        
        # Si la configuración es válida, creamos y mostramos la ventana principal.
        if config_data:
            server_url = f"http://127.0.0.1:{PORT}"
            window = MainWindow(
                poi_name=config_data["poi_name"],
                poi_coords=config_data["poi_coords"],
                server_url=server_url,
                server_dir=SERVER_DIR
            )
            window.show()
            sys.exit(app.exec()) # Iniciar el bucle de eventos de la aplicación.
    else:
        # Si el usuario cancela, la aplicación se cierra limpiamente.
        sys.exit(0)
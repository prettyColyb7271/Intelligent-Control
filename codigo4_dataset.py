import serial
import cv2
import numpy as np
import time
import sys
import os
from datetime import datetime

# --- CONFIGURACIÓN DE ESCALA (AJUSTA ESTO) ---
# Mide cuántos píxeles ocupa 1mm en tu pantalla y cámbialo aquí:
PIXELS_PER_MM = 5.3  

# --- CONFIGURACIÓN DE RUTAS ---
BASE_PATH = r"C:\Users\Lindita\Desktop\CONTROL INTELIGENTE (CI)\PROYECTO\DATASET_GARBANZO"
RUTAS = {
    ord('s'): ("Sanos", os.path.join(BASE_PATH, "Sanos")),
    ord('h'): ("Humedad", os.path.join(BASE_PATH, "Humedad")),
    ord('o'): ("Piedras", os.path.join(BASE_PATH, "Piedras")),
    ord('d'): ("Danados", os.path.join(BASE_PATH, "Danados"))
}

for nombre, ruta in RUTAS.values():
    os.makedirs(ruta, exist_ok=True)

# --- CONEXIÓN SERIAL ---
PUERTO = 'COM18'
BAUDIOS = 500000 

try:
    ser = serial.Serial(PUERTO, BAUDIOS, timeout=0.01)
    ser.set_buffer_size(rx_size=10**6, tx_size=10**6)
    ser.reset_input_buffer()
    print(f"✅ CONECTADO a {BAUDIOS} baudios.")
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit()

stream_bytes = b''
last_frame = None

def dibujar_regla(img):
    """ Dibuja una referencia graduada en la esquina superior izquierda """
    h, w = img.shape[:2]
    inicio_x, inicio_y = 20, 30
    color = (0, 255, 0) # Verde
    
    # Dibujar línea base de 3cm (30mm)
    largo_total_mm = 30
    pixels_totales = int(largo_total_mm * PIXELS_PER_MM)
    cv2.line(img, (inicio_x, inicio_y), (inicio_x + pixels_totales, inicio_y), color, 2)
    
    for mm in range(largo_total_mm + 1):
        x = inicio_x + int(mm * PIXELS_PER_MM)
        # Centímetros (línea larga)
        if mm % 10 == 0:
            cv2.line(img, (x, inicio_y - 10), (x, inicio_y + 10), color, 2)
            cv2.putText(img, f"{mm//10}cm", (x - 5, inicio_y + 25), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        # Milímetros (línea corta)
        elif mm % 5 == 0:
            cv2.line(img, (x, inicio_y - 5), (x, inicio_y + 5), color, 1)
            
    return img

cv2.namedWindow('VISOR', cv2.WINDOW_AUTOSIZE)

try:
    while True:
        waiting = ser.in_waiting
        if waiting > 0:
            stream_bytes += ser.read(waiting)

        start = stream_bytes.rfind(b'\xFF\xAA\x55\xFE')
        end = stream_bytes.find(b'\xff\xd9', start)

        if start != -1 and end != -1:
            jpg = stream_bytes[start+4:end+2]
            stream_bytes = stream_bytes[end+2:]

            if len(jpg) > 1000:
                img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    last_frame = img.copy() # Guardamos la original limpia
                    
                    # Dibujamos la regla solo para el VISOR
                    img_con_regla = dibujar_regla(img)
                    cv2.imshow('VISOR', img_con_regla)

        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            break
            
        elif key in RUTAS and last_frame is not None:
            nombre_clase, carpeta_destino = RUTAS[key]
            fecha_str = datetime.now().strftime("%d-%m-%Y")
            archivos_actuales = os.listdir(carpeta_destino)
            contador = len([f for f in archivos_actuales if f.endswith('.png')]) + 1
            id_str = f"{contador:03d}"
            
            nombre_archivo = f"{fecha_str}_{nombre_clase}_{id_str}.png"
            path_final = os.path.join(carpeta_destino, nombre_archivo)
            
            # Se guarda la imagen LIMPIA (sin la regla dibujada encima)
            cv2.imwrite(path_final, last_frame)
            print(f"📸 Guardado: {nombre_archivo}")

        if len(stream_bytes) > 150000:
            stream_bytes = b''

except KeyboardInterrupt:
    print("\nProceso detenido.")
finally:
    ser.close()
    cv2.destroyAllWindows()
import serial
import cv2
import numpy as np
import time
import sys
import os
from datetime import datetime

# --- CONFIGURACIÓN DE ESCALA ---
PIXELS_PER_MM = 13

# --- CONFIGURACIÓN DE RUTAS ---
BASE_PATH = r"C:\Users\Lindita\Desktop\CONTROL INTELIGENTE (CI)\PROYECTO\DATASET_GARBANZO"
RUTAS = {
    ord('s'): ("Sanos", os.path.join(BASE_PATH, "Sanos")),
    ord('h'): ("Humedad", os.path.join(BASE_PATH, "Humedad")),
    ord('o'): ("Piedras", os.path.join(BASE_PATH, "Piedras")),
    ord('d'): ("Danados", os.path.join(BASE_PATH, "Danados")),
    ord('e'): ("Entrenamiento", os.path.join(BASE_PATH, "Entrenamiento"))
}

for nombre, ruta in RUTAS.values():
    os.makedirs(ruta, exist_ok=True)

# --- CONEXIÓN SERIAL ---
PUERTO = 'COM8' 
BAUDIOS = 500000 

try:
    ser = serial.Serial(
        port=PUERTO, 
        baudrate=BAUDIOS, 
        timeout=0.1,
        dsrdtr=False,
        rtscts=False
    )
    
    ser.dtr = False
    ser.rts = False
    
    ser.set_buffer_size(rx_size=10**7, tx_size=10**7)
    ser.reset_input_buffer()
    
    print(f"✅ CONECTADO en {PUERTO}.")
    print("Controles: 's','h','o','d','e' para capturar | 'r' para escala | 'q' salir")
    
except Exception as e:
    print(f"❌ Error al conectar: {e}")
    sys.exit()

stream_bytes = b''
last_frame = None

def dibujar_regla_gris(img):
    temp_img = img.copy()
    h, w = temp_img.shape[:2]
    inicio_y = 40
    color_negro = (0, 0, 0)
    
    cv2.line(temp_img, (0, inicio_y), (w, inicio_y), color_negro, 1)
    max_mm = int(w / PIXELS_PER_MM)
    
    for mm in range(max_mm + 1):
        x = int(mm * PIXELS_PER_MM)
        if mm % 10 == 0:
            cv2.line(temp_img, (x, inicio_y - 15), (x, inicio_y + 15), color_negro, 2)
            if x < w - 20: 
                cv2.putText(temp_img, f"{mm//10}cm", (x + 2, inicio_y - 20), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.35, color_negro, 1)
        elif mm % 5 == 0:
            cv2.line(temp_img, (x, inicio_y - 8), (x, inicio_y + 8), color_negro, 1)
        else:
            cv2.line(temp_img, (x, inicio_y - 4), (x, inicio_y + 4), color_negro, 1)
            
    return temp_img

cv2.namedWindow('VISOR', cv2.WINDOW_AUTOSIZE)

try:
    while True:
        waiting = ser.in_waiting
        if waiting > 0:
            stream_bytes += ser.read(waiting)
            
            if len(stream_bytes) > 500000:
                stream_bytes = stream_bytes[-250000:]

        start = stream_bytes.find(b'\xff\xd8')
        end = stream_bytes.find(b'\xff\xd9', start)

        if start != -1 and end != -1:
            jpg = stream_bytes[start:end+2]
            stream_bytes = stream_bytes[end+2:]

            if len(jpg) > 1000:
                img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    last_frame = img.copy() 
                    img_visualizacion = dibujar_regla_gris(img)
                    cv2.imshow('VISOR', img_visualizacion)
                else:
                    stream_bytes = b''

        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            break
        
        elif key == ord('r') and last_frame is not None:
            foto_con_regla = dibujar_regla_gris(last_frame)
            path_ref = os.path.join(BASE_PATH, f"REFERENCIA_ESCALA_{PIXELS_PER_MM}PXMM.png")
            cv2.imwrite(path_ref, foto_con_regla)
            print(f"📏 Referencia guardada: {os.path.basename(path_ref)}")

        elif key in RUTAS and last_frame is not None:
            nombre_clase, carpeta_destino = RUTAS[key]
            fecha_str = datetime.now().strftime("%d-%m-%Y")
            
            # --- LÓGICA DE CONTADOR MEJORADA ---
            archivos_existentes = [f for f in os.listdir(carpeta_destino) if f.startswith(f"{fecha_str}_{nombre_clase}")]
            
            if archivos_existentes:
                numeros = []
                for f in archivos_existentes:
                    try:
                        # Buscamos el número justo antes de la extensión .png
                        partes = f.replace('.png', '').split('_')
                        numeros.append(int(partes[-1]))
                    except:
                        continue
                contador = max(numeros) + 1 if numeros else 1
            else:
                contador = 1
            
            nombre_archivo = f"{fecha_str}_{nombre_clase}_{PIXELS_PER_MM}PXMM_{contador:03d}.png"
            cv2.imwrite(os.path.join(carpeta_destino, nombre_archivo), last_frame)
            print(f"📸 Foto guardada en {nombre_clase}: {nombre_archivo}")

except KeyboardInterrupt:
    pass
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
    cv2.destroyAllWindows()
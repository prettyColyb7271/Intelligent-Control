import serial
import cv2
import numpy as np
import time
import sys
import os

# --- CONFIGURACIÓN DE RUTAS ---
BASE_PATH = r"C:\Users\Lindita\Desktop\CONTROL INTELIGENTE (CI)\PROYECTO\dataset_garbanzos"
RUTAS = {
    ord('s'): os.path.join(BASE_PATH, "sanos"),
    ord('h'): os.path.join(BASE_PATH, "humedad_moho"),
    ord('o'): os.path.join(BASE_PATH, "otros"),
    ord('d'): os.path.join(BASE_PATH, "partidos_danados")
}

for ruta in RUTAS.values():
    os.makedirs(ruta, exist_ok=True)

# --- CONEXIÓN SERIAL OPTIMIZADA ---
PUERTO = 'COM18'
BAUDIOS = 115200 

try:
    # Bajamos el timeout para que el bucle sea más rápido
    ser = serial.Serial(PUERTO, BAUDIOS, timeout=0.01)
    ser.set_buffer_size(rx_size=10**6, tx_size=10**6) # Buffer de sistema grande
    ser.reset_input_buffer()
    print(f"✅ CONECTADO. Presiona las teclas para clasificar.")
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit()

stream_bytes = b''
last_frame = None

# Crear ventana una sola vez
cv2.namedWindow('VISOR', cv2.WINDOW_AUTOSIZE)

try:
    while True:
        # 1. Leer todo lo que haya en el buffer de golpe para vaciarlo rápido
        waiting = ser.in_waiting
        if waiting > 0:
            stream_bytes += ser.read(waiting)

        # 2. Buscar marcadores (solo procesar la ÚLTIMA imagen del buffer para no ir con retraso)
        start = stream_bytes.rfind(b'\xFF\xAA\x55\xFE') # rfind busca la más reciente
        end = stream_bytes.find(b'\xff\xd9', start)

        if start != -1 and end != -1:
            jpg = stream_bytes[start+4:end+2]
            # Limpiamos el buffer de todo lo anterior a esta imagen
            stream_bytes = stream_bytes[end+2:]

            # Decodificar solo si parece un tamaño de imagen real (evita procesar basura)
            if len(jpg) > 1000:
                img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    last_frame = img
                    cv2.imshow('VISOR', img)

        # 3. Control de teclado
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key in RUTAS and last_frame is not None:
            path = os.path.join(RUTAS[key], f"garbanzo_{int(time.time()*1000)}.png")
            cv2.imwrite(path, last_frame)
            print(f"📸 Captura guardada en: {os.path.basename(RUTAS[key])}")

        # 4. Limpieza agresiva para evitar que la ESP32 "pese"
        if len(stream_bytes) > 100000:
            stream_bytes = b'' # Reset total si se acumula basura

except KeyboardInterrupt:
    pass
finally:
    ser.close()
    cv2.destroyAllWindows()
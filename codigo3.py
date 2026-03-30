import serial
import cv2
import numpy as np
import time
import sys

PUERTO = 'COM18'
BAUDIOS = 115200

try:
    ser = serial.Serial(PUERTO, BAUDIOS, timeout=0.05)
    ser.reset_input_buffer()
    print(f"CONECTADO A {PUERTO}. Esperando datos del ESP32...")
    time.sleep(2)
except Exception as e:
    print(f"Error al abrir el puerto: {e}")
    sys.exit()

stream_bytes = b''
last_frame = None

cv2.namedWindow('VISOR', cv2.WINDOW_NORMAL)
cv2.resizeWindow('VISOR', 900, 700)

print("Presiona 'q' para salir | 'f' para tomar foto")

try:
    while True:
        data = ser.read(2048)
        if data:
            stream_bytes += data

        # Buscar imagen completa
        start = stream_bytes.find(b'\xFF\xAA\x55\xFE')
        end = stream_bytes.find(b'\xff\xd9')

        if start != -1 and end != -1 and end > start:
            jpg = stream_bytes[start+4:end+2]
            stream_bytes = stream_bytes[end+2:]

            img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)

            if img is not None:
                last_frame = img
                cv2.imshow('VISOR', img)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        if key == ord('f') and last_frame is not None:
            filename = f"foto_{int(time.time())}.jpg"
            cv2.imwrite(filename, last_frame)
            print(f"📸 Foto guardada como {filename}")

        # Limitar buffer
        if len(stream_bytes) > 150000:
            stream_bytes = stream_bytes[-100000:]

except KeyboardInterrupt:
    print("\nUsuario interrumpió el programa.")
except Exception as e:
    print(f"Error en el flujo: {e}")
finally:
    # Siempre liberar puerto y destruir ventanas
    if ser.is_open:
        try:
            ser.reset_input_buffer()
            ser.close()
            print("Puerto COM liberado ✅")
        except Exception as e:
            print(f"No se pudo cerrar el puerto: {e}")
    cv2.destroyAllWindows()
    print("Programa cerrado correctamente.")
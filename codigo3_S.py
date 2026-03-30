import serial
import cv2
import numpy as np
import time
import sys
import time

ser = serial.Serial('COM12', 115200, timeout=1) # Ajusta al puerto real
ser.set_buffer_size(rx_size=128000)
ser.reset_input_buffer() # Borra el texto de inicio del shield
time.sleep(2)            # Espera a que la cámara estabilice el sensor
print("Shield MB listo. Iniciando visor...")

# CONFIGURACIÓN - Asegúrate que en Arduino diga COM12
PUERTO = 'COM14' 
BAUDIOS = 115200 

try:
    ser = serial.Serial(PUERTO, BAUDIOS, timeout=0.1)
    ser.reset_input_buffer()
    print(f"CONECTADO A {PUERTO}. Esperando datos del ESP32...")
    time.sleep(2)
except Exception as e:
    print(f"Error: {e}")
    sys.exit()

stream_bytes = b''
cv2.namedWindow('VISOR', cv2.WINDOW_AUTOSIZE)

print("Iniciando bucle de lectura... (Presiona 'q' para salir)")

while True:
    try:
        # Forzamos la lectura aunque haya poco en el buffer
        data = ser.read(ser.in_waiting or 1)
        if data:
            stream_bytes += data
            
            start = stream_bytes.find(b'\xFF\xAA\x55\xFE')
            if start != -1:
                end = stream_bytes.find(b'\xff\xd9', start)
                if end != -1:
                    jpg = stream_bytes[start+4:end+2]
                    stream_bytes = stream_bytes[end+2:]
                    
                    img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                    if img is not None:
                        cv2.imshow('VISOR', img)
        
        # El waitKey es el que mantiene viva la ventana
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
            
    except Exception as e:
        print(f"Error en el flujo: {e}")
        break

ser.close()
cv2.destroyAllWindows()
print("Puerto liberado y programa cerrado.")
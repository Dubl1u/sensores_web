import serial
import MySQLdb
from datetime import datetime
import time

# ⚙️ AJUSTA ESTO SEGÚN TU SISTEMA
# En Windows usa "COM3", "COM4", etc.
# En Linux o Mac suele ser "/dev/ttyACM0" o "/dev/ttyUSB0"
arduino_port = 'COM3'  # 👈 CAMBIA ESTO
baud_rate = 9600

# Conexión con Arduino
ser = serial.Serial(arduino_port, baud_rate)
time.sleep(2)  # Esperar a que el puerto esté listo

# Conexión con MySQL (XAMPP)
db = MySQLdb.connect(
    host="localhost",
    user="root",
    passwd="",      # normalmente vacío en XAMPP
    db="sensores"
)

cursor = db.cursor()

print("Leyendo datos del Arduino y guardando en MySQL... (Ctrl+C para salir)")

try:
    while True:
        line = ser.readline().decode('utf-8').strip()
        print("Dato recibido:", line)

        # Espera que Arduino mande los datos en formato CSV:
        # temp_dht,hum,temp_bmp,pres,lux
        try:
            temp_dht, hum, temp_bmp, pres, lux = map(float, line.split(','))
            fecha = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            query = "INSERT INTO lecturas (fecha, temp_dht, humedad, temp_bmp, presion, luz) VALUES (%s, %s, %s, %s, %s, %s)"
            values = (fecha, temp_dht, hum, temp_bmp, pres, lux)
            cursor.execute(query, values)
            db.commit()

            print(f"✅ Guardado en MySQL: {values}")

        except ValueError:
            print("⚠️ Dato inválido recibido, se omite.")

        time.sleep(1)

except KeyboardInterrupt:
    print("\nPrograma detenido por el usuario.")

finally:
    cursor.close()
    db.close()
    ser.close()

"""
ESP8266 (MicroPython) - Lectura de umbral desde Firestore + control del LED integrado
Proyecto: home-iot-0-01
Documento: iot_bd/esp8266_01 -> { threshold: <number> }

Requiere subir al dispositivo (junto a este script) la librería 'urequests.py'
de micropython-lib, ya que no viene incluida por defecto en el firmware:
https://github.com/micropython/micropython-lib/blob/master/python-ecosys/urequests/urequests.py
"""

import network
import time
import urequests
from machine import Pin
import dht

# ---------- CONFIGURACIÓN ----------
WIFI_SSID = "euss"
WIFI_PASSWORD = "Eusebi0Monter0"

FIRESTORE_URL = (
    "https://firestore.googleapis.com/v1/projects/home-iot-0-01/"
    "databases/(default)/documents/iot_bd/esp8266_01"
)

# LED integrado: Pin(2) en la mayoría de placas ESP8266 (NodeMCU, Wemos D1 mini).
# Activo en LOW: value(0) = encendido, value(1) = apagado. Ajusta si tu placa difiere.
led = Pin(2, Pin.OUT)
led.value(1)  # apagado al arrancar

sensor = dht.DHT11(Pin(14))

POLL_INTERVAL_S = 30  # ~2.880 lecturas/día, muy por debajo del límite gratuito (50.000/día)

current_threshold = None


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando a WiFi...")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        timeout = time.time() + 20
        while not wlan.isconnected() and time.time() < timeout:
            time.sleep(0.5)
    if wlan.isconnected():
        print("Conectado. IP:", wlan.ifconfig()[0])
    else:
        print("No se pudo conectar a WiFi")
    return wlan.isconnected()


def fetch_threshold():
    """Consulta el documento en Firestore y devuelve el valor de 'threshold' (int) o None si falla."""
    try:
        response = urequests.get(FIRESTORE_URL)
        data = response.json()
        response.close()
        raw_value = data["fields"]["threshold"]["integerValue"]
        return int(raw_value)
    except Exception as e:
        print("Error leyendo el umbral:", e)
        return None


def read_temperature():
    """Lee el DHT11 y devuelve la temperatura en °C, o None si falla la lectura."""
    try:
        sensor.measure()
        return sensor.temperature()
    except Exception as e:
        print("Error leyendo el DHT11:", e)
        return None


def main():
    global current_threshold

    connect_wifi()
    last_poll = 0

    while True:
        if not network.WLAN(network.STA_IF).isconnected():
            connect_wifi()

        now = time.time()
        if last_poll == 0 or now - last_poll >= POLL_INTERVAL_S:
            last_poll = now
            new_threshold = fetch_threshold()
            if new_threshold is not None:
                current_threshold = new_threshold
                print("Umbral actualizado:", current_threshold)
            else:
                print("No se pudo actualizar el umbral; se mantiene el valor anterior.")

        if current_threshold is not None:
            temp = read_temperature()
            if temp is not None:
                print("Temperatura:", temp, "| Umbral:", current_threshold)
                led.value(0 if temp > current_threshold else 1)

        time.sleep(2)


main()
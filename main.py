import json
import os
import requests

# 1. Función para obtener icono y porcentaje de variación
def obtener_tendencia(actual, anterior):
    if anterior is None or anterior == 0:
        return "➡️ (0.00%)"
    
    variacion = ((actual - anterior) / anterior) * 100
    if variacion > 0:
        return f"🟢 ⬆️ (+{variacion:.2f}%)"
    elif variacion < 0:
        return f"🔴 ⬇️ ({variacion:.2f}%)"
    else:
        return "⚪ ➡️ (0.00%)"

# 2. Funciones para consultar APIs Reales
def obtener_tasas_bcv():
    url = "https://ve.dolarapi.com/v1/dolares"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        dolar = None
        euro = None
        for item in data:
            if item.get("fuente") == "oficial":
                dolar = float(item.get("promedio"))
            elif item.get("fuente") == "euro":
                euro = float(item.get("promedio"))
        return dolar, euro
    except Exception as e:
        print(f"Error al obtener tasas BCV: {e}")
        return None, None

def obtener_tasa_binance():
    url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
    payload = {
        "asset": "USDT",
        "fiat": "VES",
        "merchantCheck": False,
        "page": 1,
        "payTypes": [],
        "publisherType": None,
        "rows": 5,
        "tradeType": "BUY"
    }
    try:
        response = requests.post(url, json=payload, timeout=10)
        data = response.json()
        # Promedio de los primeros 5 anuncios de compra en P2P
        precios = [float(adv["adv"]["price"]) for adv in data["data"]]
        return sum(precios) / len(precios)
    except Exception as e:
        print(f"Error al obtener Binance P2P: {e}")
        return None

# 3. Obtención de Tasas Reales
tasa_dolar_bcv, tasa_euro_bcv = obtener_tasas_bcv()
tasa_binance = obtener_tasa_binance()

# Validación por si falla alguna API
if not all([tasa_dolar_bcv, tasa_euro_bcv, tasa_binance]):
    print("Error: No se pudieron obtener todas las tasas en tiempo real.")
    exit()

# 4. Cargar historial previo
HISTORIAL_FILE = "tasas_historial.json"
historial = {}
if os.path.exists(HISTORIAL_FILE):
    with open(HISTORIAL_FILE, "r") as f:
        historial = json.load(f)

# 5. Calcular Promedio
promedio_tasas = (tasa_dolar_bcv + tasa_euro_bcv + tasa_binance) / 3

# 6. Calcular tendencias
tend_dolar = obtener_tendencia(tasa_dolar_bcv, historial.get("dolar"))
tend_euro = obtener_tendencia(tasa_euro_bcv, historial.get("euro"))
tend_binance = obtener_tendencia(tasa_binance, historial.get("binance"))

# 7. Actualizar el archivo de historial local
nuevo_historial = {
    "dolar": tasa_dolar_bcv,
    "euro": tasa_euro_bcv,
    "binance": tasa_binance
}
with open(HISTORIAL_FILE, "w") as f:
    json.dump(nuevo_historial, f)

# 8. Construir el mensaje formateado para Telegram
mensaje = f"""📊 **REPORTE DE TASAS FINANCIERAS**

💵 **Dólar BCV:** {tasa_dolar_bcv:.2f} Bs {tend_dolar}
💶 **Euro BCV:** {tasa_euro_bcv:.2f} Bs {tend_euro}
🟡 **Binance P2P (USDT):** {tasa_binance:.2f} Bs {tend_binance}

📈 **Promedio General:** **{promedio_tasas:.2f} Bs**
"""

print(mensaje)
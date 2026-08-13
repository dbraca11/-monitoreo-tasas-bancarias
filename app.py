from flask import Flask, request, jsonify
import requests
import os
import json

app = Flask(__name__)

def obtener_tasas_bcv():
    headers = {"User-Agent": "Mozilla/5.0"}
    dolar, euro = None, None
    
    # 1. Obtener Dólar BCV
    try:
        res_dolar = requests.get("https://ve.dolarapi.com/v1/dolares/oficial", headers=headers, timeout=10)
        if res_dolar.status_code == 200:
            dolar = float(res_dolar.json().get("promedio", 0))
    except Exception as e:
        print(f"Error Dolar BCV: {e}")

    # 2. Obtener Euro BCV
    try:
        res_euro = requests.get("https://ve.dolarapi.com/v1/euros/oficial", headers=headers, timeout=10)
        if res_euro.status_code == 200:
            euro = float(res_euro.json().get("promedio", 0))
    except Exception as e:
        print(f"Error Euro BCV: {e}")

    return dolar, euro

def obtener_tasa_binance():
    url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "*/*",
        "Content-Type": "application/json"
    }
    payload = {
        "asset": "USDT", "fiat": "VES", "merchantCheck": False,
        "page": 1, "payTypes": [], "publisherType": None,
        "rows": 5, "tradeType": "BUY"
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        data = response.json()
        precios = [float(adv["adv"]["price"]) for adv in data.get("data", [])]
        return sum(precios) / len(precios) if precios else None
    except Exception as e:
        print(f"Error Binance: {e}")
        return None

def obtener_tendencia(actual, anterior):
    if actual is None or anterior is None or anterior == 0:
        return "➡️ (0.00%)"
    variacion = ((actual - anterior) / anterior) * 100
    if variacion > 0:
        return f"🟢 ⬆️ (+{variacion:.2f}%)"
    elif variacion < 0:
        return f"🔴 ⬇️ ({variacion:.2f}%)"
    else:
        return "⚪ ➡️ (0.00%)"

def generar_mensaje_reporte():
    tasa_dolar_bcv, tasa_euro_bcv = obtener_tasas_bcv()
    tasa_binance = obtener_tasa_binance()

    if tasa_dolar_bcv is None and tasa_euro_bcv is None and tasa_binance is None:
        return "⚠️ Error al consultar las fuentes de información. Intenta en unos minutos."

    HISTORIAL_FILE = "/tmp/tasas_historial.json"
    historial = {}
    if os.path.exists(HISTORIAL_FILE):
        try:
            with open(HISTORIAL_FILE, "r") as f:
                historial = json.load(f)
        except Exception:
            historial = {}

    tend_dolar = obtener_tendencia(tasa_dolar_bcv, historial.get("dolar"))
    tend_euro = obtener_tendencia(tasa_euro_bcv, historial.get("euro"))
    tend_binance = obtener_tendencia(tasa_binance, historial.get("binance"))

    nuevos_datos = {}
    if tasa_dolar_bcv: nuevos_datos["dolar"] = tasa_dolar_bcv
    if tasa_euro_bcv: nuevos_datos["euro"] = tasa_euro_bcv
    if tasa_binance: nuevos_datos["binance"] = tasa_binance
    
    try:
        with open(HISTORIAL_FILE, "w") as f:
            json.dump(nuevos_datos, f)
    except Exception as e:
        print(f"Error al guardar historial: {e}")

    str_dolar = f"{tasa_dolar_bcv:.2f} Bs {tend_dolar}" if tasa_dolar_bcv else "No disponible"
    str_euro = f"{tasa_euro_bcv:.2f} Bs {tend_euro}" if tasa_euro_bcv else "No disponible"
    str_binance = f"{tasa_binance:.2f} Bs {tend_binance}" if tasa_binance else "No disponible"

    tasas_validas = [t for t in [tasa_dolar_bcv, tasa_euro_bcv, tasa_binance] if t is not None]
    promedio = sum(tasas_validas) / len(tasas_validas) if tasas_validas else 0

    return f"""📊 **REPORTE DE TASAS FINANCIERAS**

💵 **Dólar BCV:** {str_dolar}
💶 **Euro BCV:** {str_euro}
🟡 **Binance P2P (USDT):** {str_binance}

📈 **Promedio General:** **{promedio:.2f} Bs**
"""

def enviar_mensaje_telegram(chat_id, texto):
    TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    if TOKEN and chat_id:
        requests.post(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": texto, "parse_mode": "Markdown"}
        )

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.get_json()
    if data and "message" in data and "text" in data["message"]:
        texto = data["message"]["text"].lower().strip()
        chat_id = data["message"]["chat"]["id"]
        
        # Respuesta manual al escribir estatus o /estatus
        if texto in ["estatus", "/estatus", "tasas"]:
            respuesta_texto = generar_mensaje_reporte()
            enviar_mensaje_telegram(chat_id, respuesta_texto)

    return jsonify({"status": "ok"}), 200

# Endpoint invocado por el cron automático
@app.route('/ejecutar-cron', methods=['GET', 'POST'])
def ejecutar_cron():
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if chat_id:
        reporte = generar_mensaje_reporte()
        enviar_mensaje_telegram(chat_id, reporte)
        return jsonify({"status": "reporte enviado con éxito"}), 200
    else:
        return jsonify({"error": "TELEGRAM_CHAT_ID no configurado en entorno"}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
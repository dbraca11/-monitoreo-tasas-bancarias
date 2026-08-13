# 📊 Bot de Monitoreo de Tasas Financieras (VE)

Un servicio automatizado desarrollado en Python y Flask que consulta en tiempo real las tasas de cambio oficiales del Banco Central de Venezuela (Dólar y Euro) y el mercado P2P de Binance (USDT/VES). Envía reportes detallados y tendencias porcentuales a través de un Bot de Telegram.

---

## ⚙️ ¿Cómo Funciona?

1. **Consulta de Tasas:**
   * **Dólar BCV & Euro BCV:** Obtenidos directamente desde la API pública de `dolarapi.com`.
   * **Binance P2P:** Extrae el promedio de los primeros 5 anuncios de compra de USDT a VES en el mercado C2C de Binance.
2. **Cálculo de Tendencia e Historial:**
   * Guarda localmente la última tasa registrada (`/tmp/tasas_historial.json`) para calcular la variación porcentual entre actualizaciones:
     $$\text{Variación (\%)} = \left( \frac{\text{Tasa Actual} - \text{Tasa Anterior}}{\text{Tasa Anterior}} \right) \times 100$$
3. **Flujo de Notificaciones (Doble Modalidad):**
   * **Respuesta Manual:** Cuando un usuario envía la palabra `estatus`, `/estatus` o `tasas` en Telegram, el bot procesa la petición por Webhook y responde al instante.
   * **Reporte Programado:** Ejecuciones automatizadas invocan el endpoint `/ejecutar-cron` para generar y transmitir la tarjeta informativa sin necesidad de interacción previa.

---

## 📐 Diagrama de Arquitectura

```text
               +----------------------------------+
               |  GitLab CI/CD Pipeline Schedules |
               |   (Lun - Vie: 8am, 12pm, 6pm)    |
               +----------------+-----------------+
                                | (HTTP POST /ejecutar-cron)
                                v
+------------------+   +------------------+   +------------------------+
|   Usuario en     |-->|   App en Render  |-->|  APIs Externas         |
|    Telegram      |<--|  (Flask Server)  |<--|  - DolarApi (BCV)      |
+------------------+   +------------------+   |  - Binance C2C (USDT)  |
  (Manual: estatus)       |            ^      +------------------------+
                          v            |
                       +------------------+
                       | Historial Local  |
                       |  (/tmp/*.json)   |
                       +------------------+


🗺️ Roadmap de Mejoras
[x] Integración de tasa oficial Dólar BCV y Euro BCV.

[x] Integración de tasa promedio Binance P2P (USDT).

[x] Cálculo de variación porcentual respecto a la lectura anterior.

[x] Webhook activo para consultas manuales mediante comandos.

[x] Endpoint dedicado /ejecutar-cron para ejecuciones silenciosas.

[x] Automatización con GitLab CI/CD Pipeline Schedules.

[ ] Próximamente: Guardado del historial en base de datos persistente (PostgreSQL / Supabase) para mantener métricas tras reinicios de Render.

[ ] Próximamente: Generación de gráficas de tendencia semanal/mensual enviadas como imagen al chat.

[ ] Próximamente: Alertas avanzadas de volatilidad si el dólar paralelo/oficial sube o baja más de un 3% en una sola lectura.

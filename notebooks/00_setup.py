# Databricks notebook source
# MAGIC %md
# MAGIC ¿Dónde vive la config? Un solo JSON: catálogo, schema y Volume. Si mañana sumamos un país, no tocamos código.

# COMMAND ----------

import json
import os

def ruta_config():
    candidatos = []
    try:
        aqui = os.path.dirname(os.path.abspath(__file__))
        candidatos.append(os.path.join(aqui, "..", "config", "fuentes.json"))
    except NameError:
        pass
    candidatos.append(os.path.join(os.getcwd(), "..", "config", "fuentes.json"))
    candidatos.append(os.path.join(os.getcwd(), "config", "fuentes.json"))
    for c in candidatos:
        ruta = os.path.normpath(c)
        if os.path.isfile(ruta):
            return ruta
    raise FileNotFoundError(
        "No encontré config/fuentes.json. cwd=" + os.getcwd()
    )

ruta = ruta_config()
with open(ruta, encoding="utf-8") as f:
    cfg = json.load(f)

catalogo = cfg["catalogo"]
schema = cfg["schema"]
volume = cfg["volume"]
print("config:", ruta)
print("destino:", f"{catalogo}.{schema}.{volume}")

# COMMAND ----------

# MAGIC %md
# MAGIC ¿Qué pasa si corro el setup dos veces? `IF NOT EXISTS` → no rompe y no borra lo que ya está.

# COMMAND ----------

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalogo}.{schema}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalogo}.{schema}.{volume}")
print(f"listo: schema {catalogo}.{schema} y volume {volume}")

# COMMAND ----------

# MAGIC %md
# MAGIC ¿La key se filtra si la imprimo? Databricks muestra `[REDACTED]`. Esa es la prueba de que el secret no sale en el video ni en el log.

# COMMAND ----------

api_key = dbutils.secrets.get("jsearch", "api_key")
print("secret jsearch/api_key =", api_key)
print("si ves [REDACTED], el secret existe y no se filtró")

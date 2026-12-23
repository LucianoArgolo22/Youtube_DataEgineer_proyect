# Databricks notebook source
# MAGIC %md
# MAGIC ¿Por qué Trends entra a mano? No hay API abierta de Google Trends. Es la única carga manual del proyecto, y por eso se documenta: el CSV sale del repo y se copia al Volume, write-once.

# COMMAND ----------

import json
import os
from datetime import datetime, timezone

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

def ruta_notebooks_relativa(*partes):
    candidatos = []
    try:
        aqui = os.path.dirname(os.path.abspath(__file__))
        candidatos.append(os.path.join(aqui, *partes))
    except NameError:
        pass
    candidatos.append(os.path.join(os.getcwd(), *partes))
    candidatos.append(os.path.join(os.getcwd(), "notebooks", *partes))
    for c in candidatos:
        ruta = os.path.normpath(c)
        if os.path.exists(ruta):
            return ruta
    return os.path.normpath(candidatos[0])

with open(ruta_config(), encoding="utf-8") as f:
    cfg = json.load(f)

catalogo = cfg["catalogo"]
schema = cfg["schema"]
volume = cfg["volume"]
volumen_root = f"/Volumes/{catalogo}/{schema}/{volume}"
hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")
print("ingested_date:", hoy)
print("volume:", volumen_root)

# COMMAND ----------

# MAGIC %md
# MAGIC ¿Qué pasa si corro esto dos veces? Si el archivo ya está en esa `ingested_date`, skip. Bronze no se pisa.

# COMMAND ----------

import shutil

archivos = ["trends_youtube.csv", "trends_web.csv"]
destino_dir = os.path.join(volumen_root, "trends", f"ingested_date={hoy}")
os.makedirs(destino_dir, exist_ok=True)

for nombre in archivos:
    origen = ruta_notebooks_relativa("..", "data", "manual", nombre)
    destino = os.path.join(destino_dir, nombre)
    if os.path.exists(destino):
        print("ya en bronze, no piso:", destino)
        continue
    if not os.path.isfile(origen):
        raise FileNotFoundError("no está el CSV en el repo: " + origen)
    shutil.copyfile(origen, destino)
    print("copié", origen, "→", destino)

# COMMAND ----------

# MAGIC %md
# MAGIC ¿Puedo mirar las primeras filas sin limpiar? Sí. El preview lee el CSV crudo. En estos archivos del repo la línea 1 ya es el encabezado de columnas (`Time`, …); no hay 1–2 líneas extra de Google. Limpiar es silver, no bronze.

# COMMAND ----------

import pandas as pd

for nombre in archivos:
    path = os.path.join(destino_dir, nombre)
    print("===", nombre, "===")
    # skiprows=0: inspeccioné el CSV local; la primera línea ya es el header
    df = pd.read_csv(path, skiprows=0)
    print(df.head())
    print()

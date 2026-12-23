# Databricks notebook source
# MAGIC %md
# MAGIC ¿Qué foto estoy bajando, y puedo ensayar sin gastar requests? `snapshot_date` marca la foto. `dry_run=true` muestra qué pediría sin llamar a la API.

# COMMAND ----------

from datetime import datetime, timezone

hoy_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d")
dbutils.widgets.text("snapshot_date", hoy_utc)
dbutils.widgets.dropdown("dry_run", "false", ["true", "false"])

snapshot_date = dbutils.widgets.get("snapshot_date").strip()
dry_run = dbutils.widgets.get("dry_run").strip().lower() == "true"
print("snapshot_date:", snapshot_date)
print("dry_run:", dry_run)

# COMMAND ----------

# MAGIC %md
# MAGIC ¿Dónde están países, roles e idiomas? En config. El notebook no hardcodea Brasil ni los nombres de los roles.

# COMMAND ----------

import json
import os
import time

import requests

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

with open(ruta_config(), encoding="utf-8") as f:
    cfg = json.load(f)

catalogo = cfg["catalogo"]
schema = cfg["schema"]
volume = cfg["volume"]
js = cfg["jsearch"]
volumen_root = f"/Volumes/{catalogo}/{schema}/{volume}"

if not dry_run:
    api_key = dbutils.secrets.get("jsearch", "api_key")
else:
    api_key = None
    print("dry_run: no leo el secret ni llamo a la API")

# COMMAND ----------

# MAGIC %md
# MAGIC ¿Por qué la ubicación va en el texto? Porque probando, country=br solo trajo 1 oferta en una semana: un resultado demasiado malo para ser cierto se investiga antes de creerlo.

# COMMAND ----------

print("ejemplo de query:", "data engineer", js["paises"][0]["ubicacion"]["en"])

# COMMAND ----------

# MAGIC %md
# MAGIC ¿Qué pasa si corro esto dos veces? No re-pido lo que ya está en bronze → no gasto presupuesto. Bronze es inmutable: nunca se sobrescribe.

# COMMAND ----------

URL = "https://jsearch.p.rapidapi.com/search-v2"
HOST = "jsearch.p.rapidapi.com"
UA = "ia-vs-data-engineer/0.1 (proyecto educativo)"
MIN_RESTANTES = js["min_requests_restantes"]
PAGINAS = js["paginas_por_busqueda"]
DATE_POSTED = js["date_posted"]

resumen = []
requests_gastados = 0
frenar_todo = False


def ruta_bronze(country, rol, idioma, pagina):
    nombre = f"{rol}__{idioma}__p{pagina}.json"
    return os.path.join(
        volumen_root,
        "jsearch",
        f"snapshot_date={snapshot_date}",
        f"country={country}",
        nombre,
    )


def leer_jobs_y_cursor(path):
    with open(path, encoding="utf-8") as f:
        body = json.load(f)
    data = body.get("data") or {}
    jobs = data.get("jobs") or []
    cursor = data.get("cursor")
    return jobs, cursor


def guardar_inmutable(path, texto):
    carpeta = os.path.dirname(path)
    os.makedirs(carpeta, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto)
    if os.path.exists(path):
        os.remove(tmp)
        raise FileExistsError(path)
    os.rename(tmp, path)


def pedir(params):
    headers = {
        "x-rapidapi-key": api_key,
        "x-rapidapi-host": HOST,
        "User-Agent": UA,
    }
    ultimo_error = None
    for intento in range(1, 4):
        try:
            r = requests.get(URL, headers=headers, params=params, timeout=30)
        except requests.RequestException as e:
            ultimo_error = str(e)
            print(f"  red/error intento {intento}/3: {e}")
            time.sleep(2 * intento)
            continue

        if r.status_code in (401, 403):
            print(f"  {r.status_code} — no reintento. body: {r.text[:500]}")
            return r, "auth"

        if r.status_code == 429 or r.status_code >= 500:
            print(f"  {r.status_code} intento {intento}/3, backoff")
            ultimo_error = f"HTTP {r.status_code}"
            time.sleep(2 * intento)
            continue

        if r.status_code >= 400:
            print(f"  HTTP {r.status_code}: {r.text[:500]}")
            return r, "error"

        return r, "ok"

    print(f"  agoté reintentos: {ultimo_error}")
    return None, "error"


def chequear_presupuesto(remaining):
    global frenar_todo
    if remaining is None or remaining == "":
        print("  remaining: (header ausente)")
        return
    print("  remaining:", remaining)
    try:
        n = int(remaining)
    except ValueError:
        return
    if n < MIN_RESTANTES:
        frenar_todo = True
        raise RuntimeError(
            f"Presupuesto JSearch bajo: quedan {n} requests "
            f"(mínimo {MIN_RESTANTES}). Freno todo el notebook."
        )


for pais in js["paises"]:
    if frenar_todo:
        break
    country = pais["codigo"]
    ubicacion = pais.get("ubicacion") or {}

    for rol, queries in js["roles"].items():
        if frenar_todo:
            break

        for idioma in js["idiomas_busqueda"]:
            if frenar_todo:
                break

            query_rol = queries.get(idioma)
            if not query_rol:
                print(f"salteo {rol}/{idioma}: no hay query para ese idioma")
                continue

            sufijo = ubicacion.get(idioma)
            if not sufijo:
                print(f"salteo {rol}/{idioma}: no hay ubicación para ese idioma")
                continue

            query = f"{query_rol} {sufijo}"
            cursor = None
            cortar_busqueda = False

            for pagina in range(1, PAGINAS + 1):
                if cortar_busqueda or frenar_todo:
                    break
                if pagina > 1 and not cursor:
                    print(f"  {rol} {idioma}: sin cursor, no pido p{pagina}")
                    break

                path = ruta_bronze(country, rol, idioma, pagina)
                fila = {
                    "rol": rol,
                    "idioma": idioma,
                    "pagina": pagina,
                    "estado": None,
                    "n_jobs": None,
                    "remaining": None,
                }

                if os.path.exists(path):
                    jobs, cursor = leer_jobs_y_cursor(path)
                    fila["estado"] = "ya_existia"
                    fila["n_jobs"] = len(jobs)
                    print(f"ya en bronze, no gasto request: {path}")
                    resumen.append(fila)
                    if not jobs or not cursor:
                        print(f"  {rol} {idioma} p{pagina}: sin jobs o sin cursor, corto páginas")
                        break
                    continue

                params = {
                    "query": query,
                    "country": country,
                    "date_posted": DATE_POSTED,
                    "num_pages": 1,
                }
                if cursor:
                    params["cursor"] = cursor

                print(f"pido {country} {rol} {idioma} p{pagina} query={query!r} cursor={cursor!r}")

                if dry_run:
                    fila["estado"] = "dry_run"
                    resumen.append(fila)
                    print("  dry_run: no llamo a la API; páginas siguientes dependen del cursor")
                    break

                r, estado_http = pedir(params)
                requests_gastados += 1
                time.sleep(1)

                remaining = None
                if r is not None:
                    remaining = r.headers.get("x-ratelimit-requests-remaining")
                    fila["remaining"] = remaining
                    chequear_presupuesto(remaining)

                if estado_http == "auth":
                    fila["estado"] = "error"
                    resumen.append(fila)
                    cortar_busqueda = True
                    break

                if estado_http != "ok" or r is None:
                    fila["estado"] = "error"
                    resumen.append(fila)
                    cortar_busqueda = True
                    break

                try:
                    body = r.json()
                except ValueError:
                    print("  body no es JSON")
                    fila["estado"] = "error"
                    resumen.append(fila)
                    cortar_busqueda = True
                    break

                data = body.get("data") or {}
                jobs = data.get("jobs") or []
                cursor = data.get("cursor")

                guardar_inmutable(path, r.text)
                fila["n_jobs"] = len(jobs)

                if not jobs:
                    fila["estado"] = "sin_resultados"
                    resumen.append(fila)
                    print(f"  0 jobs, no pido más páginas")
                    break

                fila["estado"] = "nuevo"
                resumen.append(fila)
                print(f"  guardé {len(jobs)} jobs → {path}")

                if not cursor:
                    print("  sin cursor, no pido más páginas")
                    break

# COMMAND ----------

# MAGIC %md
# MAGIC ¿Cuánto gasté en esta corrida? La tabla cierra la foto: qué era nuevo, qué ya estaba, y cuántos requests salieron del plan.

# COMMAND ----------

import pandas as pd

df = pd.DataFrame(resumen)
print("requests gastados en esta corrida:", requests_gastados)
if len(df) == 0:
    print("sin filas en el resumen")
else:
    try:
        display(df)
    except NameError:
        print(df.to_string(index=False))

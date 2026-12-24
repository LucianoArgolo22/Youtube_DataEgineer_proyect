# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# TBD (To be determined)

# roles = ['data analyst', 'data engineer', 'ai', 'fde', 'data scientist']
# paises = ['ar', 'br', 'mx', 'us', 'co', 'ca']

# COMMAND ----------

roles = ['data', 'data analyst', 'data engineer', 'ai', 'forward deployed', 'data scientist']
paises = ['ar', 'br']
MAX_PAGES = 100
PAGE_SLEEP_S = 0.5
MAX_RETRIES = 3


# COMMAND ----------

# MAGIC %sql
# MAGIC -- API RAPID API
# MAGIC -- https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch/pricing

# COMMAND ----------

import time
import requests
from itertools import product

api_key = dbutils.secrets.get("jsearch3", "rapidapi_key")

ENDPOINT = "https://jsearch.p.rapidapi.com/search-v2"
HOST = "jsearch.p.rapidapi.com"


def job_keys(job: dict) -> set:
    keys = set()
    job_id = job.get("job_id")
    apply_link = job.get("job_apply_link")
    if job_id:
        keys.add(("id", str(job_id)))
    if apply_link:
        keys.add(("link", str(apply_link)))
    return keys


def request_search_v2(params: dict, api_key: str, max_retries: int = MAX_RETRIES) -> tuple[dict, int]:
    headers = {"x-rapidapi-key": api_key, "x-rapidapi-host": HOST}
    last_error = None
    consumed = 0
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(ENDPOINT, params=params, headers=headers, timeout=30)
            consumed += 1
        except requests.RequestException as exc:
            last_error = str(exc)
            if attempt < max_retries:
                time.sleep(2 ** (attempt - 1))
                continue
            err = RuntimeError(last_error)
            err.consumed = consumed
            raise err from exc
        if resp.status_code in {401, 403}:
            err = RuntimeError(f"HTTP {resp.status_code}")
            err.consumed = consumed
            raise err
        if resp.status_code == 429 or resp.status_code >= 500:
            last_error = f"HTTP {resp.status_code}"
            if attempt < max_retries:
                time.sleep(2 ** (attempt - 1))
                continue
            err = RuntimeError(last_error)
            err.consumed = consumed
            raise err
        if resp.status_code != 200:
            err = RuntimeError(f"HTTP {resp.status_code}")
            err.consumed = consumed
            raise err
        return resp.json(), consumed
    err = RuntimeError(last_error or "request failed")
    err.consumed = consumed
    raise err


def paginar_busqueda(
    query: str,
    country: str,
    api_key: str,
    max_pages: int = MAX_PAGES,
    sleep_s: float = PAGE_SLEEP_S,
) -> dict:
    jobs = []
    seen = set()
    cursor = None
    pages = 0
    n_jobs = 0
    requests_n = 0
    page_stats = []
    stop_reason = None
    error_msg = None
    try:
        while True:
            if pages >= max_pages:
                stop_reason = "max_pages"
                break
            params = {"query": query, "country": country, "num_pages": 1}
            if cursor:
                params["cursor"] = cursor
            payload, consumed = request_search_v2(params, api_key)
            requests_n += consumed
            pages += 1
            page_jobs = (((payload or {}).get("data") or {}).get("jobs")) or []
            n_jobs += len(page_jobs)
            new_jobs = 0
            for job in page_jobs:
                keys = job_keys(job)
                if keys and keys.isdisjoint(seen):
                    new_jobs += 1
                seen |= keys
                jobs.append({**job, "search_role": query, "search_country": country})
            page_stats.append(
                {
                    "page": pages,
                    "n_jobs": len(page_jobs),
                    "n_new": new_jobs,
                    "has_cursor": bool(((payload or {}).get("data") or {}).get("cursor")),
                }
            )
            if not page_jobs:
                stop_reason = "empty_page"
                break
            if new_jobs == 0:
                stop_reason = "no_new_jobs"
                break
            cursor = ((payload or {}).get("data") or {}).get("cursor") or None
            if not cursor:
                stop_reason = "no_cursor"
                break
            if pages >= max_pages:
                stop_reason = "max_pages"
                break
            time.sleep(sleep_s)
    except Exception as exc:
        stop_reason = "error"
        error_msg = str(exc)
        requests_n += int(getattr(exc, "consumed", 0) or 0)
    unique_ids = {job.get("job_id") for job in jobs if job.get("job_id")}
    return {
        "search_role": query,
        "search_country": country,
        "jobs": jobs,
        "pages": pages,
        "n_jobs": n_jobs,
        "n_unique": len(unique_ids),
        "stop_reason": stop_reason,
        "exhausted": stop_reason not in {"max_pages", "error"},
        "error_msg": error_msg,
        "requests": requests_n,
        "page_stats": page_stats,
    }


def obtener_data(roles: list, paises: list) -> tuple[list, list, int]:
    resultado = []
    logs = []
    total_requests = 0
    for role, pais in product(roles, paises):
        out = paginar_busqueda(role, pais, api_key, MAX_PAGES, PAGE_SLEEP_S)
        resultado.extend(out["jobs"])
        logs.append(out)
        total_requests += out["requests"]
        if out["stop_reason"] == "error":
            print(f"ERROR {role!r} {pais}: {out['error_msg']}")
    return resultado, logs, total_requests

# COMMAND ----------

#job_id, job_title, employer_name, job_publisher, job_apply_link, job_description, job_is_remote, job_posted_at, job_country, job_salary, job_salary_string, job_min_salary, job_max_salary, job_salarr_period

# COMMAND ----------

from pyspark.sql.types import StructType, StructField, StringType, BooleanType, DoubleType

campos = [
    "job_id", "job_title", "employer_name", "job_publisher", "job_apply_link",
    "job_description", "job_is_remote", "job_posted_at", "job_country",
    "job_salary", "job_salary_string", "job_min_salary", "job_max_salary", "job_salary_period",
    "search_role", "search_country"
]



schema = StructType([
    StructField("job_id", StringType()),
    StructField("job_title", StringType()),
    StructField("employer_name", StringType()),
    StructField("job_publisher", StringType()),
    StructField("job_apply_link", StringType()),
    StructField("job_description", StringType()),
    StructField("job_is_remote", BooleanType()),
    StructField("job_posted_at", StringType()),
    StructField("job_country", StringType()),
    StructField("job_salary", StringType()),
    StructField("job_salary_string", StringType()),
    StructField("job_min_salary", DoubleType()),
    StructField("job_max_salary", DoubleType()),
    StructField("job_salary_period", StringType()),
    StructField("search_role", StringType()),
    StructField("search_country", StringType()),
])

jobs, search_logs, total_requests = obtener_data(roles, paises)

filas = [
    {
        **{c: j.get(c) for c in campos},
        "job_min_salary": float(j["job_min_salary"]) if j.get("job_min_salary") is not None else None,
        "job_max_salary": float(j["job_max_salary"]) if j.get("job_max_salary") is not None else None,
        "job_salary": str(j["job_salary"]) if j.get("job_salary") is not None else None,
    }
    for j in jobs
]

df = spark.createDataFrame(filas, schema=schema)
df.createOrReplaceTempView("jobs_temp")

# COMMAND ----------

# MAGIC %sql
# MAGIC
# MAGIC MERGE INTO jobs.bronze.jsearch_jobs as target
# MAGIC USING jobs_temp as source
# MAGIC ON target.job_apply_link = source.job_apply_link
# MAGIC
# MAGIC WHEN NOT MATCHED THEN
# MAGIC     insert *

# COMMAND ----------

from datetime import datetime, date
from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    IntegerType,
    BooleanType,
    TimestampType,
    DateType,
)

run_ts = datetime.utcnow()
run_date = date.today()
log_schema = StructType([
    StructField("run_ts", TimestampType(), False),
    StructField("run_date", DateType(), False),
    StructField("search_role", StringType(), True),
    StructField("search_country", StringType(), True),
    StructField("pages", IntegerType(), True),
    StructField("n_jobs", IntegerType(), True),
    StructField("n_unique", IntegerType(), True),
    StructField("stop_reason", StringType(), True),
    StructField("exhausted", BooleanType(), True),
    StructField("error_msg", StringType(), True),
])
log_rows = [
    (
        run_ts,
        run_date,
        item["search_role"],
        item["search_country"],
        int(item["pages"]),
        int(item["n_jobs"]),
        int(item["n_unique"]),
        item["stop_reason"],
        bool(item["exhausted"]),
        item["error_msg"],
    )
    for item in search_logs
]
spark.createDataFrame(log_rows, schema=log_schema).write.mode("append").saveAsTable(
    "jobs.bronze.search_log"
)

print("resumen por busqueda")
for item in search_logs:
    print(
        f"{item['search_role']}|{item['search_country']}|pages={item['pages']}|"
        f"avisos={item['n_jobs']}|unicos={item['n_unique']}|stop={item['stop_reason']}"
    )
print(f"total_requests={total_requests}")

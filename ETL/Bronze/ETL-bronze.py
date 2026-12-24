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

# COMMAND ----------

# MAGIC %sql
# MAGIC -- API RAPID API
# MAGIC -- https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch/pricing

# COMMAND ----------

import requests
from itertools import product

api_key = dbutils.secrets.get("jsearch3", "rapidapi_key")

def obtener_data(roles: list, paises: list) -> list:
    resultado = []
    for role, pais in product(roles, paises):
        cursor = None
        while True:
            params = {"query": role, "country": pais, "num_pages": 1}
            if cursor:
                params["cursor"] = cursor
            r = requests.get(
                "https://jsearch.p.rapidapi.com/search-v2",
                params=params,
                headers={"x-rapidapi-key": api_key, "x-rapidapi-host": "jsearch.p.rapidapi.com"},
                timeout=30,
            )
            data = r.json()["data"]
            jobs = data["jobs"]
            resultado.extend({**job, "search_role": role, "search_country": pais} for job in jobs)
            cursor = data.get("cursor")
            if not jobs or not cursor:
                break
    return resultado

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

jobs = obtener_data(roles, paises)

filas = [
    {
        **{c: j.get(c) for c in campos},
        "job_min_salary": float(j["job_min_salary"]) if j.get("job_min_salary") is not None else None,
        "job_max_salary": float(j["job_max_salary"]) if j.get("job_max_salary") is not None else None,
        "job_salary": str(j["job_salary"]) if j.get("job_salary") is not None else None,
    }
    for j in jobs
]

df = spark.createDataFrame(filas, schema=schema).dropDuplicates(["job_apply_link", "search_role", "search_country"])
df.createOrReplaceTempView("jobs_temp")

# COMMAND ----------

# MAGIC %sql
# MAGIC
# MAGIC MERGE INTO jobs.bronze.jsearch_jobs as target
# MAGIC USING jobs_temp as source
# MAGIC ON  target.job_apply_link = source.job_apply_link
# MAGIC AND target.search_role    = source.search_role
# MAGIC AND target.search_country = source.search_country
# MAGIC
# MAGIC WHEN NOT MATCHED THEN
# MAGIC     insert *

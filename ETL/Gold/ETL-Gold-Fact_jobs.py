# Databricks notebook source
# MAGIC %sql
# MAGIC MERGE INTO jobs.gold.fact_job_post AS t
# MAGIC USING (
# MAGIC   SELECT
# MAGIC     xxhash64(job_id, coalesce(rol_detectado, 'N/A'))                                                    AS id_job_post,
# MAGIC     job_id,
# MAGIC     xxhash64(coalesce(search_role, 'N/A'), coalesce(rol_detectado, 'N/A'), coalesce(es_ambiguo, false)) AS id_role,
# MAGIC     xxhash64(coalesce(trim(employer_name), 'N/A'), coalesce(trim(job_publisher), 'N/A'))                AS id_employer,
# MAGIC     CAST(date_format(actual_date, 'yyyyMMdd') AS INT)                                                   AS id_fecha,
# MAGIC     actual_date,
# MAGIC     job_posted_at,
# MAGIC     job_country,
# MAGIC     job_is_remote,
# MAGIC     job_min_salary,
# MAGIC     job_max_salary,
# MAGIC     job_apply_link
# MAGIC   FROM jobs.silver.jsearch_jobs_roles
# MAGIC   WHERE job_id IS NOT NULL
# MAGIC ) AS s
# MAGIC ON t.id_job_post = s.id_job_post
# MAGIC WHEN MATCHED AND (
# MAGIC      t.job_min_salary IS DISTINCT FROM s.job_min_salary
# MAGIC   OR t.job_max_salary IS DISTINCT FROM s.job_max_salary
# MAGIC   OR t.job_apply_link IS DISTINCT FROM s.job_apply_link
# MAGIC ) THEN UPDATE SET
# MAGIC   job_min_salary = s.job_min_salary,
# MAGIC   job_max_salary = s.job_max_salary,
# MAGIC   job_apply_link = s.job_apply_link
# MAGIC WHEN NOT MATCHED THEN
# MAGIC   INSERT (
# MAGIC     id_job_post,
# MAGIC     job_id,
# MAGIC     id_role,
# MAGIC     id_employer,
# MAGIC     id_fecha,
# MAGIC     actual_date,
# MAGIC     job_posted_at,
# MAGIC     job_country,
# MAGIC     job_is_remote,
# MAGIC     job_min_salary,
# MAGIC     job_max_salary,
# MAGIC     job_apply_link
# MAGIC   )
# MAGIC   VALUES (
# MAGIC     s.id_job_post,
# MAGIC     s.job_id,
# MAGIC     s.id_role,
# MAGIC     s.id_employer,
# MAGIC     s.id_fecha,
# MAGIC     s.actual_date,
# MAGIC     s.job_posted_at,
# MAGIC     s.job_country,
# MAGIC     s.job_is_remote,
# MAGIC     s.job_min_salary,
# MAGIC     s.job_max_salary,
# MAGIC     s.job_apply_link
# MAGIC   );

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE VIEW jobs.gold.v_jobs_mom_yoy AS
# MAGIC WITH mensual AS (
# MAGIC   SELECT
# MAGIC     year(actual_date)  AS anio,
# MAGIC     month(actual_date) AS mes,
# MAGIC     count(DISTINCT job_id) AS n_avisos
# MAGIC   FROM jobs.gold.fact_job_post
# MAGIC   GROUP BY year(actual_date), month(actual_date)
# MAGIC )
# MAGIC SELECT
# MAGIC   anio,
# MAGIC   mes,
# MAGIC   n_avisos,
# MAGIC   lag(n_avisos, 1)  OVER (ORDER BY anio, mes) AS n_avisos_mes_anterior,
# MAGIC   lag(n_avisos, 12) OVER (ORDER BY anio, mes) AS n_avisos_anio_anterior,
# MAGIC   n_avisos - lag(n_avisos, 1)  OVER (ORDER BY anio, mes) AS delta_mom,
# MAGIC   n_avisos - lag(n_avisos, 12) OVER (ORDER BY anio, mes) AS delta_yoy,
# MAGIC   CASE
# MAGIC     WHEN lag(n_avisos, 1) OVER (ORDER BY anio, mes) IS NULL
# MAGIC       OR lag(n_avisos, 1) OVER (ORDER BY anio, mes) = 0 THEN NULL
# MAGIC     ELSE (n_avisos - lag(n_avisos, 1) OVER (ORDER BY anio, mes))
# MAGIC          / lag(n_avisos, 1) OVER (ORDER BY anio, mes)
# MAGIC   END AS pct_mom,
# MAGIC   CASE
# MAGIC     WHEN lag(n_avisos, 12) OVER (ORDER BY anio, mes) IS NULL
# MAGIC       OR lag(n_avisos, 12) OVER (ORDER BY anio, mes) = 0 THEN NULL
# MAGIC     ELSE (n_avisos - lag(n_avisos, 12) OVER (ORDER BY anio, mes))
# MAGIC          / lag(n_avisos, 12) OVER (ORDER BY anio, mes)
# MAGIC   END AS pct_yoy
# MAGIC FROM mensual;

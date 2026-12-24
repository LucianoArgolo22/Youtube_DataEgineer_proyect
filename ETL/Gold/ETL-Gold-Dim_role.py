# Databricks notebook source
# MAGIC %sql
# MAGIC MERGE INTO jobs.gold.dim_role AS t
# MAGIC USING (
# MAGIC   SELECT DISTINCT
# MAGIC     xxhash64(coalesce(search_role, 'N/A'), coalesce(rol_detectado, 'N/A'), coalesce(es_ambiguo, false)) AS id_dim,
# MAGIC     coalesce(search_role, 'N/A')   AS search_role,
# MAGIC     coalesce(rol_detectado, 'N/A') AS rol_detectado,
# MAGIC     coalesce(es_ambiguo, false)    AS es_ambiguo
# MAGIC   FROM jobs.silver.jsearch_jobs_roles
# MAGIC ) AS s
# MAGIC ON t.id_dim = s.id_dim
# MAGIC WHEN NOT MATCHED THEN
# MAGIC   INSERT (
# MAGIC     id_dim,
# MAGIC     search_role,
# MAGIC     rol_detectado,
# MAGIC     es_ambiguo
# MAGIC   )
# MAGIC   VALUES (
# MAGIC     s.id_dim,
# MAGIC     s.search_role,
# MAGIC     s.rol_detectado,
# MAGIC     s.es_ambiguo
# MAGIC   );

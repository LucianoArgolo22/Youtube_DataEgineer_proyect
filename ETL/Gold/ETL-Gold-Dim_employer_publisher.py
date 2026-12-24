# Databricks notebook source
# MAGIC %sql
# MAGIC MERGE INTO jobs.gold.dim_employer_publisher AS t
# MAGIC USING (
# MAGIC   SELECT DISTINCT
# MAGIC     xxhash64(coalesce(trim(employer_name), 'N/A'), coalesce(trim(job_publisher), 'N/A')) AS id_employer,
# MAGIC     coalesce(trim(employer_name), 'N/A') AS employer_name,
# MAGIC     coalesce(trim(job_publisher), 'N/A') AS job_publisher
# MAGIC   FROM jobs.silver.jsearch_jobs_roles
# MAGIC ) AS s
# MAGIC ON t.id_employer = s.id_employer
# MAGIC WHEN NOT MATCHED THEN
# MAGIC   INSERT (
# MAGIC     id_employer,
# MAGIC     employer_name,
# MAGIC     job_publisher
# MAGIC   )
# MAGIC   VALUES (
# MAGIC     s.id_employer,
# MAGIC     s.employer_name,
# MAGIC     s.job_publisher
# MAGIC   );

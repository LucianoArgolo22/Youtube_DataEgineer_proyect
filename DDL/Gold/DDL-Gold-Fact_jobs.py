# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS jobs.gold.fact_job_post (
# MAGIC   id_job_post     BIGINT  NOT NULL COMMENT 'xxhash64(job_id, rol_detectado)',
# MAGIC   job_id          STRING  COMMENT 'Dimensión degenerada: usar count(DISTINCT) para contar avisos',
# MAGIC   id_role         BIGINT  NOT NULL,
# MAGIC   id_employer     BIGINT  NOT NULL,
# MAGIC   id_fecha        INT     NOT NULL,
# MAGIC   actual_date     DATE,
# MAGIC   job_posted_at   STRING  COMMENT 'Raw (ej. "hace 17 horas")',
# MAGIC   job_country     STRING, -- degenerate_dimension
# MAGIC   job_is_remote   BOOLEAN,
# MAGIC   job_min_salary  DOUBLE,
# MAGIC   job_max_salary  DOUBLE,
# MAGIC   job_apply_link  STRING -- degenerate_dimension
# MAGIC )
# MAGIC USING DELTA
# MAGIC COMMENT 'Gold: un registro por aviso x rol detectado';

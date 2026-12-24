# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS jobs.bronze.search_log (
# MAGIC   run_ts          TIMESTAMP COMMENT 'Timestamp UTC de la corrida',
# MAGIC   run_date        DATE      COMMENT 'Fecha de la corrida',
# MAGIC   search_role     STRING    COMMENT 'Termino usado en la busqueda',
# MAGIC   search_country  STRING    COMMENT 'Pais usado en la busqueda',
# MAGIC   pages           INT       COMMENT 'Paginas pedidas en esa busqueda',
# MAGIC   n_jobs          INT       COMMENT 'Avisos devueltos por la API',
# MAGIC   n_unique        INT       COMMENT 'job_id distintos en esa busqueda',
# MAGIC   stop_reason     STRING    COMMENT 'no_cursor|empty_page|no_new_jobs|max_pages|error',
# MAGIC   exhausted       BOOLEAN   COMMENT 'True si stop_reason no es max_pages ni error',
# MAGIC   error_msg       STRING    COMMENT 'Detalle si stop_reason = error'
# MAGIC )
# MAGIC USING DELTA
# MAGIC COMMENT 'Bronze: log de paginacion por busqueda y corrida'
# MAGIC TBLPROPERTIES (
# MAGIC   'delta.enableChangeDataFeed' = 'true'
# MAGIC );

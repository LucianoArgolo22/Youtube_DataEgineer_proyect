# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS jobs.bronze.jsearch_jobs (
# MAGIC   job_id              STRING  COMMENT 'ID único del aviso en JSearch',
# MAGIC   job_title           STRING  COMMENT 'Título del puesto',
# MAGIC   employer_name       STRING  COMMENT 'Empresa empleadora',
# MAGIC   job_publisher       STRING  COMMENT 'Sitio donde se publicó (LinkedIn, Indeed, etc.)',
# MAGIC   job_apply_link      STRING  COMMENT 'Link para postularse',
# MAGIC   job_description     STRING  COMMENT 'Descripción completa del aviso',
# MAGIC   job_is_remote       BOOLEAN COMMENT 'Indica si el puesto es remoto',
# MAGIC   job_posted_at       STRING  COMMENT 'Fecha de publicación (raw, sin parsear)',
# MAGIC   job_country         STRING  COMMENT 'País del aviso',
# MAGIC   job_salary          STRING  COMMENT 'Salario raw',
# MAGIC   job_salary_string   STRING  COMMENT 'Salario como texto',
# MAGIC   job_min_salary      DOUBLE  COMMENT 'Salario mínimo',
# MAGIC   job_max_salary      DOUBLE  COMMENT 'Salario máximo',
# MAGIC   job_salary_period   STRING  COMMENT 'Período del salario (YEAR, MONTH, HOUR)',
# MAGIC   search_role         STRING  COMMENT 'Rol usado en la búsqueda',
# MAGIC   search_country      STRING  COMMENT 'País usado en la búsqueda'
# MAGIC )
# MAGIC USING DELTA
# MAGIC COMMENT 'Bronze: avisos de empleo crudos de la API JSearch'
# MAGIC TBLPROPERTIES (
# MAGIC   'delta.enableChangeDataFeed' = 'true'
# MAGIC );

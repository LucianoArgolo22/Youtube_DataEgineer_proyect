# Databricks notebook source
# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS jobs.silver.jsearch_jobs_roles (
# MAGIC   job_id              STRING  COMMENT 'ID del aviso en JSearch',
# MAGIC   employer_name       STRING  COMMENT 'Empresa empleadora',
# MAGIC   job_publisher       STRING  COMMENT 'Sitio donde se publicó',
# MAGIC   job_apply_link      STRING  COMMENT 'Link para postularse',
# MAGIC   job_description     STRING  COMMENT 'Descripción completa del aviso',
# MAGIC   job_is_remote       BOOLEAN COMMENT 'Indica si el puesto es remoto',
# MAGIC   job_posted_at       STRING  COMMENT 'Fecha de publicación (raw)',
# MAGIC   actual_date         DATE    COMMENT 'Fecha de carga del registro',
# MAGIC   job_country         STRING  COMMENT 'País del aviso',
# MAGIC   job_min_salary      DOUBLE  COMMENT 'Salario mínimo',
# MAGIC   job_max_salary      DOUBLE  COMMENT 'Salario máximo',
# MAGIC   job_salary_string   STRING  COMMENT 'Salario como texto',
# MAGIC   search_role         STRING  COMMENT 'Rol usado en la búsqueda',
# MAGIC   rol_detectado       STRING  COMMENT 'Rol detectado por la regla (una fila por rol)',
# MAGIC   es_ambiguo          BOOLEAN COMMENT 'True si el título coincidió con más de un rol'
# MAGIC )
# MAGIC USING DELTA
# MAGIC CLUSTER BY (rol_detectado, actual_date)
# MAGIC COMMENT 'Silver: avisos de JSearch con rol detectado, explotados por rol'
# MAGIC TBLPROPERTIES (
# MAGIC   'delta.enableChangeDataFeed' = 'true'
# MAGIC );
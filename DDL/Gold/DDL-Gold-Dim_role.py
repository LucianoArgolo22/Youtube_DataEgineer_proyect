# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS jobs.gold.dim_role (
# MAGIC   id_dim         BIGINT  NOT NULL COMMENT 'xxhash64(search_role, rol_detectado, es_ambiguo)',
# MAGIC   search_role    STRING  COMMENT 'Búsqueda que trajo el aviso',
# MAGIC   rol_detectado  STRING  COMMENT 'Rol detectado por la regla de clasificación',
# MAGIC   es_ambiguo     BOOLEAN COMMENT 'True si el aviso tiene más de un rol',
# MAGIC   CONSTRAINT pk_dim_role PRIMARY KEY (id_dim)
# MAGIC )
# MAGIC USING DELTA
# MAGIC COMMENT 'Gold: ¿QUÉ? Rol buscado y rol detectado';
# MAGIC

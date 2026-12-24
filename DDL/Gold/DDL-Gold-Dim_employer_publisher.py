# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS jobs.gold.dim_employer_publisher (
# MAGIC   id_employer    BIGINT NOT NULL COMMENT 'xxhash64(employer_name, job_publisher)',
# MAGIC   employer_name  STRING COMMENT 'Empresa empleadora',
# MAGIC   job_publisher  STRING COMMENT 'Sitio donde se publicó',
# MAGIC   CONSTRAINT pk_dim_employer PRIMARY KEY (id_employer)
# MAGIC )
# MAGIC USING DELTA
# MAGIC COMMENT 'Gold: ¿QUIÉN? Empresa y publicador';

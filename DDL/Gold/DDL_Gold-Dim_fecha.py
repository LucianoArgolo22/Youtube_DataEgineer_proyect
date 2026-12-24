# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS jobs.gold.dim_fecha (
# MAGIC   id_fecha          INT     NOT NULL COMMENT 'yyyyMMdd',
# MAGIC   fecha             DATE,
# MAGIC   anio              INT,
# MAGIC   trimestre         INT,
# MAGIC   mes               INT,
# MAGIC   nombre_mes        STRING,
# MAGIC   semana            DATE    COMMENT 'Lunes de la semana',
# MAGIC   nro_semana        INT     COMMENT 'Semana ISO del año',
# MAGIC   dia               INT     COMMENT 'Día del mes',
# MAGIC   nro_dia           INT     COMMENT '1 = lunes ... 7 = domingo',
# MAGIC   es_fin_de_semana  BOOLEAN,
# MAGIC   CONSTRAINT pk_dim_fecha PRIMARY KEY (id_fecha)
# MAGIC )
# MAGIC USING DELTA
# MAGIC COMMENT 'Gold: ¿CUÁNDO? Calendario';

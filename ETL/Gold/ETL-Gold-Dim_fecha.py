# Databricks notebook source
# MAGIC %sql --SCD type 0
# MAGIC MERGE INTO jobs.gold.dim_fecha AS t
# MAGIC USING (
# MAGIC   SELECT
# MAGIC     CAST(date_format(fecha, 'yyyyMMdd') AS INT) AS id_fecha,
# MAGIC     fecha,
# MAGIC     year(fecha)                                  AS anio,
# MAGIC     quarter(fecha)                               AS trimestre,
# MAGIC     month(fecha)                                 AS mes,
# MAGIC     element_at(array('enero','febrero','marzo','abril','mayo','junio','julio',
# MAGIC                      'agosto','septiembre','octubre','noviembre','diciembre'), month(fecha)) AS nombre_mes,
# MAGIC     CAST(date_trunc('WEEK', fecha) AS DATE)      AS semana,
# MAGIC     weekofyear(fecha)                            AS nro_semana,
# MAGIC     day(fecha)                                   AS dia,
# MAGIC     weekday(fecha) + 1                           AS nro_dia,
# MAGIC     weekday(fecha) >= 5                          AS es_fin_de_semana
# MAGIC   FROM (
# MAGIC     SELECT explode(sequence(DATE'2026-01-01', DATE'2030-12-31', INTERVAL 1 DAY)) AS fecha
# MAGIC   )
# MAGIC ) AS s
# MAGIC ON t.id_fecha = s.id_fecha
# MAGIC WHEN NOT MATCHED THEN
# MAGIC   INSERT (
# MAGIC     id_fecha,
# MAGIC     fecha,
# MAGIC     anio,
# MAGIC     trimestre,
# MAGIC     mes,
# MAGIC     nombre_mes,
# MAGIC     semana,
# MAGIC     nro_semana,
# MAGIC     dia,
# MAGIC     nro_dia,
# MAGIC     es_fin_de_semana
# MAGIC   )
# MAGIC   VALUES (
# MAGIC     s.id_fecha,
# MAGIC     s.fecha,
# MAGIC     s.anio,
# MAGIC     s.trimestre,
# MAGIC     s.mes,
# MAGIC     s.nombre_mes,
# MAGIC     s.semana,
# MAGIC     s.nro_semana,
# MAGIC     s.dia,
# MAGIC     s.nro_dia,
# MAGIC     s.es_fin_de_semana
# MAGIC   );

# COMMAND ----------

# MAGIC %sql
# MAGIC select * from jobs.gold.dim_fecha;

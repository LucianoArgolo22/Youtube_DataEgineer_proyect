# Databricks notebook source
# MAGIC %sql
# MAGIC
# MAGIC --Api Rapid Api
# MAGIC --https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch/pricing
# MAGIC CREATE OR REPLACE TEMP VIEW Validacion_datos  AS
# MAGIC WITH base AS (
# MAGIC   SELECT job_id, job_title, search_role, lower(trim(job_title)) AS t
# MAGIC   FROM jobs.bronze.jobs_bronze
# MAGIC ),
# MAGIC flags AS (
# MAGIC   SELECT *,
# MAGIC     t RLIKE r'forward deployed|\bfde\b' AS f_fde,
# MAGIC     t RLIKE r'data\s*eng|engenheiro de dados|ingenier[oa] de datos|data platform engineer|engineer,? data platforms?|desarrollador sql|sql developer' AS f_de,
# MAGIC     t RLIKE r'data scien|cientista de dados|cient[ií]fic[oa] de datos' AS f_ds,
# MAGIC     t RLIKE r'(?<!master )data analy|analista (\S+ )?de datos(?! maestros)|\bbi\b|business intelligence|reporting|analytics|data storytelling|data business analyst|revenue data' AS f_da,
# MAGIC     t RLIKE r'machine learning|\bml\s+(engineer|data)|mlops|&\s*ml\b' AS f_ml,
# MAGIC     NOT (t RLIKE r'forward deployed|\bfde\b')
# MAGIC       AND t RLIKE r'\b(ai|ia|llm|genai)\s+(engineer|engineering|developer|researcher|sdet|deployment)|artificial intelligence (platform |software )?(engineer|architect)|engenheiro de (ai|ia)|ingenier[oa] de (ia|ai)|agentic|generative ai|llmops|ai-native' AS f_ai,
# MAGIC     t RLIKE r'software|full.?stack|front.?end|back.?end' AS f_swe,
# MAGIC     t RLIKE r'ai train|data entry|human data|evals|expert reviewer|data qc|annotat' AS f_annot
# MAGIC   FROM base
# MAGIC ),
# MAGIC core AS (
# MAGIC   SELECT *,
# MAGIC     filter(array(
# MAGIC       CASE WHEN f_da    THEN 'data_analyst'      END,
# MAGIC       CASE WHEN f_de    THEN 'data_engineer'     END,
# MAGIC       CASE WHEN f_ds    THEN 'data_scientist'    END,
# MAGIC       CASE WHEN f_ml    THEN 'ml_engineer'       END,
# MAGIC       CASE WHEN f_ai    THEN 'ai_engineer'       END,
# MAGIC       CASE WHEN f_fde   THEN 'forward_deployed'  END,
# MAGIC       CASE WHEN f_swe   THEN 'software_engineer' END,
# MAGIC       CASE WHEN f_annot THEN 'ai_training'       END
# MAGIC     ), x -> x IS NOT NULL) AS roles_detectados
# MAGIC   FROM flags
# MAGIC )
# MAGIC SELECT
# MAGIC   job_id,
# MAGIC   job_title,
# MAGIC   search_role,
# MAGIC   roles_detectados,
# MAGIC   CASE
# MAGIC     WHEN size(roles_detectados) = 1 THEN roles_detectados[0]
# MAGIC     WHEN size(roles_detectados) > 1 THEN 'AMBIGUO'
# MAGIC     WHEN t RLIKE r'\barchitect\b|arquitect' THEN 'data_architect'
# MAGIC     WHEN t RLIKE r'governance|gobierno|data quality|calidad de datos|master data|datos maestros|data management|privacy|data leak' THEN 'data_governance'
# MAGIC     WHEN t RLIKE r'migration|migraci' THEN 'data_migration'
# MAGIC     WHEN t RLIKE r'manager|gerente|director|head|\blead\b|l[ií]der|coordinator'
# MAGIC      AND t RLIKE r'\b(data|datos|dados|ai|ia|bi|sql|analytics)\b' THEN 'data_leadership'
# MAGIC     WHEN t RLIKE r'\b(data|datos|dados|ai|sql|databricks|snowflake|etl)\b' THEN 'otro_data'
# MAGIC     ELSE 'fuera_de_scope'
# MAGIC   END AS role_family,
# MAGIC   size(roles_detectados) > 1 AS es_ambiguo
# MAGIC FROM core;

# COMMAND ----------

# MAGIC %sql
# MAGIC --CREATE OR REPLACE TEMP VIEW datos_validados_explosionados AS
# MAGIC SELECT
# MAGIC     v.job_id,
# MAGIC     v.job_title,
# MAGIC     v.search_role,
# MAGIC     r.rol_detectado,
# MAGIC     v.es_ambiguo
# MAGIC FROM Validacion_datos v
# MAGIC LATERAL VIEW explode(
# MAGIC   CASE WHEN size(v.roles_detectados) > 0 THEN v.roles_detectados
# MAGIC        ELSE array(v.role_family) END
# MAGIC ) r AS rol_detectado;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TEMP VIEW source_data as
# MAGIC Select
# MAGIC     dve.job_id as job_id,--COALESCE(dve.job_id, jb.job_id) as job_id,
# MAGIC     employer_name,
# MAGIC     job_publisher,
# MAGIC     job_apply_link,
# MAGIC     job_description,
# MAGIC     job_is_remote,
# MAGIC     job_posted_at,
# MAGIC     current_date() as actual_date,
# MAGIC     UPPER(search_country) as job_country,
# MAGIC     coalesce(job_min_salary, job_salary) as job_min_salary,
# MAGIC     coalesce(job_max_salary, job_salary) as job_max_salary,
# MAGIC     job_salary_string,
# MAGIC     jb.search_role,
# MAGIC     dve.rol_detectado,
# MAGIC     dve.es_ambiguo
# MAGIC from jobs.bronze.jobs_bronze jb
# MAGIC left join datos_validados_explosionados  dve
# MAGIC on dve.job_id = jb.job_id

# COMMAND ----------

# MAGIC %sql
# MAGIC MERGE INTO jobs.silver.jobs_silver as target
# MAGIC USING source_data as source
# MAGIC ON source.job_id = target.job_id
# MAGIC
# MAGIC WHEN NOT MATCHED THEN
# MAGIC     Insert *

# COMMAND ----------

# MAGIC %sql
# MAGIC select rol_detectado, count(*) 
# MAGIC from jobs.silver.jobs_silver
# MAGIC group by 1
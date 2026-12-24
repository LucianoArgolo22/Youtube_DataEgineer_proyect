# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %sql
# MAGIC -- Dedup bronze: clave coalesce(job_apply_link, job_id); search_roles = collect_set
# MAGIC CREATE OR REPLACE TEMP VIEW bronze_dedup AS
# MAGIC WITH keyed AS (
# MAGIC   SELECT
# MAGIC     b.*,
# MAGIC     coalesce(b.job_apply_link, b.job_id) AS dedup_key
# MAGIC   FROM jobs.bronze.jsearch_jobs b
# MAGIC   WHERE b.job_id IS NOT NULL
# MAGIC ),
# MAGIC roles AS (
# MAGIC   SELECT
# MAGIC     dedup_key,
# MAGIC     concat_ws(',', sort_array(collect_set(search_role))) AS search_roles
# MAGIC   FROM keyed
# MAGIC   GROUP BY dedup_key
# MAGIC ),
# MAGIC ranked AS (
# MAGIC   SELECT
# MAGIC     k.*,
# MAGIC     r.search_roles,
# MAGIC     row_number() OVER (
# MAGIC       PARTITION BY k.dedup_key
# MAGIC       ORDER BY k.job_posted_at DESC, k.job_id
# MAGIC     ) AS rn
# MAGIC   FROM keyed k
# MAGIC   INNER JOIN roles r ON r.dedup_key = k.dedup_key
# MAGIC )
# MAGIC SELECT
# MAGIC   job_id,
# MAGIC   job_title,
# MAGIC   employer_name,
# MAGIC   job_publisher,
# MAGIC   job_apply_link,
# MAGIC   job_description,
# MAGIC   job_is_remote,
# MAGIC   job_posted_at,
# MAGIC   job_country,
# MAGIC   job_salary,
# MAGIC   job_salary_string,
# MAGIC   job_min_salary,
# MAGIC   job_max_salary,
# MAGIC   job_salary_period,
# MAGIC   search_role,
# MAGIC   search_country,
# MAGIC   search_roles,
# MAGIC   dedup_key
# MAGIC FROM ranked
# MAGIC WHERE rn = 1;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- t = lower(trim(job_title)); h = frase buscando/looking for...
# MAGIC CREATE OR REPLACE TEMP VIEW base AS
# MAGIC SELECT
# MAGIC   d.job_id,
# MAGIC   d.job_title,
# MAGIC   d.job_description,
# MAGIC   d.search_role,
# MAGIC   lower(trim(d.job_title)) AS t,
# MAGIC   nullif(
# MAGIC     trim(
# MAGIC       regexp_extract(
# MAGIC         lower(d.job_description),
# MAGIC         r'(?:buscando|buscamos|busca|looking for|seeking|hiring)\s+(?:un/a|un\(a\)|una?|an?)?\s*([^.,\n]{3,60})',
# MAGIC         1
# MAGIC       )
# MAGIC     ),
# MAGIC     ''
# MAGIC   ) AS h
# MAGIC FROM bronze_dedup d;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TEMP VIEW Validacion_datos AS
# MAGIC WITH textos AS (
# MAGIC   SELECT job_id, 1 AS prioridad, 'titulo' AS fuente, t AS txt
# MAGIC   FROM base
# MAGIC   UNION ALL
# MAGIC   SELECT job_id, 2 AS prioridad, 'descripcion' AS fuente, h AS txt
# MAGIC   FROM base
# MAGIC   WHERE h IS NOT NULL AND h <> ''
# MAGIC ),
# MAGIC flags AS (
# MAGIC   SELECT
# MAGIC     job_id,
# MAGIC     prioridad,
# MAGIC     fuente,
# MAGIC     txt,
# MAGIC     txt RLIKE r'forward deployed|\bfde\b' AS f_fde,
# MAGIC     (
# MAGIC       txt RLIKE r'data\s*eng|data(?:\s+(?!(?:scien|analy|leak|entry|qc))\S+){1,3}\s+enginee|engineer\s*-\s*data\b(?!\s+leak)|data\s*(&|and|y|/|\+)\s*(ai|ia|analytics|cloud)\s+eng|engenheiro de dados|ingenier[oa] de datos|data platform engineer|engineer,? data platforms?|desarrollador sql|sql developer|pl/?sql|\b(tl|tech lead|dba|developer|desarrollador)\b.*\bsql\b|\bsql\b.*\b(tl|developer)\b'
# MAGIC       OR (
# MAGIC         txt RLIKE r'migration|migraci'
# MAGIC         AND txt RLIKE r'\b(data|datos|sap|erp|etl)\b'
# MAGIC       )
# MAGIC     ) AS f_de,
# MAGIC     txt RLIKE r'data scien|cientista de dados|cient[ií]fic[oa] de datos' AS f_ds,
# MAGIC     txt RLIKE r'(?<!master )data analy|data(?:\s+(?!engineer|scientist)\S+){1,2}\s+analyst|data\s+strategist|analista (\S+ )?de datos(?! maestros)|\bbi\b|business intelligence|reporting|analytics|data storytelling|data business analyst|revenue data' AS f_da,
# MAGIC     txt RLIKE r'machine learning|\bml\s+(engineer|data)|mlops|&\s*ml\b' AS f_ml,
# MAGIC     NOT (txt RLIKE r'forward deployed|\bfde\b')
# MAGIC       AND txt RLIKE r'\b(ai|ia|llm|genai)\s+(engineer|engineering|developer|researcher|sdet|deployment)|\b(ai|ia)\s*(&|and|y|/|\+)\s*data\s+eng|artificial intelligence (platform |software )?(engineer|architect)|engenheiro de (ai|ia)|ingenier[oa] de (ia|ai)|agentic|generative ai|llmops|ai-native' AS f_ai,
# MAGIC     txt RLIKE r'software|full.?stack|front.?end|back.?end' AS f_swe,
# MAGIC     txt RLIKE r'ai train|data entry|human data|evals|expert reviewer|data qc|annotat' AS f_annot
# MAGIC   FROM textos
# MAGIC ),
# MAGIC flags_n AS (
# MAGIC   SELECT
# MAGIC     *,
# MAGIC     (CAST(f_fde AS INT) + CAST(f_de AS INT) + CAST(f_ds AS INT) + CAST(f_da AS INT)
# MAGIC      + CAST(f_ml AS INT) + CAST(f_ai AS INT) + CAST(f_swe AS INT) + CAST(f_annot AS INT)) AS n_roles
# MAGIC   FROM flags
# MAGIC ),
# MAGIC elegido AS (
# MAGIC   SELECT job_id, min(prioridad) AS prioridad
# MAGIC   FROM flags_n
# MAGIC   WHERE n_roles >= 1
# MAGIC   GROUP BY job_id
# MAGIC ),
# MAGIC picked AS (
# MAGIC   SELECT f.*
# MAGIC   FROM flags_n f
# MAGIC   INNER JOIN elegido e ON e.job_id = f.job_id AND e.prioridad = f.prioridad
# MAGIC ),
# MAGIC clasificado AS (
# MAGIC   SELECT
# MAGIC     b.job_id,
# MAGIC     b.job_title,
# MAGIC     b.job_description,
# MAGIC     b.search_role,
# MAGIC     b.t,
# MAGIC     b.h,
# MAGIC     coalesce(p.fuente, 'titulo') AS fuente_rol,
# MAGIC     filter(array(
# MAGIC       CASE WHEN coalesce(p.f_da, false)    THEN 'data_analyst'      END,
# MAGIC       CASE WHEN coalesce(p.f_de, false)    THEN 'data_engineer'     END,
# MAGIC       CASE WHEN coalesce(p.f_ds, false)    THEN 'data_scientist'    END,
# MAGIC       CASE WHEN coalesce(p.f_ml, false)    THEN 'ml_engineer'       END,
# MAGIC       CASE WHEN coalesce(p.f_ai, false)    THEN 'ai_engineer'       END,
# MAGIC       CASE WHEN coalesce(p.f_fde, false)   THEN 'forward_deployed'  END,
# MAGIC       CASE WHEN coalesce(p.f_swe, false)   THEN 'software_engineer' END,
# MAGIC       CASE WHEN coalesce(p.f_annot, false) THEN 'ai_training'       END
# MAGIC     ), x -> x IS NOT NULL) AS roles_detectados,
# MAGIC     coalesce(p.n_roles, 0) AS n_roles
# MAGIC   FROM base b
# MAGIC   LEFT JOIN picked p ON p.job_id = b.job_id
# MAGIC ),
# MAGIC con_familia AS (
# MAGIC   SELECT
# MAGIC     c.*,
# MAGIC     CASE
# MAGIC       WHEN c.job_title IS NULL OR trim(c.job_title) = '' THEN 'sin_titulo'
# MAGIC       WHEN c.n_roles = 1 THEN c.roles_detectados[0]
# MAGIC       WHEN c.n_roles > 1 THEN concat_ws('+', c.roles_detectados)
# MAGIC       WHEN c.t RLIKE r'\barchitect\b|arquitect' THEN 'data_architect'
# MAGIC       WHEN c.t RLIKE r'governance|gobierno|data quality|calidad de datos|master data|datos maestros|data management|privacy|data leak' THEN 'data_analyst'
# MAGIC       WHEN c.t RLIKE r'migration|migraci' THEN 'data_engineer'
# MAGIC       WHEN c.t RLIKE r'manager|gerente|director|head|\blead\b|l[ií]der|coordinator'
# MAGIC        AND c.t RLIKE r'\b(data|datos|dados|ai|ia|bi|sql|analytics)\b' THEN 'data_leadership'
# MAGIC       WHEN c.t RLIKE r'\b(data|datos|dados|ai|sql|databricks|snowflake|etl)\b' THEN 'otro_data'
# MAGIC       ELSE 'fuera_de_scope'
# MAGIC     END AS role_family
# MAGIC   FROM clasificado c
# MAGIC ),
# MAGIC post_da AS (
# MAGIC   SELECT
# MAGIC     job_id,
# MAGIC     job_title,
# MAGIC     job_description,
# MAGIC     search_role,
# MAGIC     t,
# MAGIC     h,
# MAGIC     CASE
# MAGIC       WHEN n_roles = 0
# MAGIC        AND t RLIKE r'analista|analyst'
# MAGIC        AND lower(job_description) RLIKE r'power bi|tableau|looker|qlik'
# MAGIC        AND lower(job_description) RLIKE r'\bsql\b'
# MAGIC       THEN 'descripcion_skills'
# MAGIC       ELSE fuente_rol
# MAGIC     END AS fuente_rol,
# MAGIC     CASE
# MAGIC       WHEN n_roles = 0
# MAGIC        AND t RLIKE r'analista|analyst'
# MAGIC        AND lower(job_description) RLIKE r'power bi|tableau|looker|qlik'
# MAGIC        AND lower(job_description) RLIKE r'\bsql\b'
# MAGIC       THEN array('data_analyst')
# MAGIC       ELSE roles_detectados
# MAGIC     END AS roles_detectados,
# MAGIC     CASE
# MAGIC       WHEN n_roles = 0
# MAGIC        AND t RLIKE r'analista|analyst'
# MAGIC        AND lower(job_description) RLIKE r'power bi|tableau|looker|qlik'
# MAGIC        AND lower(job_description) RLIKE r'\bsql\b'
# MAGIC       THEN 1
# MAGIC       ELSE n_roles
# MAGIC     END AS n_roles,
# MAGIC     CASE
# MAGIC       WHEN n_roles = 0
# MAGIC        AND t RLIKE r'analista|analyst'
# MAGIC        AND lower(job_description) RLIKE r'power bi|tableau|looker|qlik'
# MAGIC        AND lower(job_description) RLIKE r'\bsql\b'
# MAGIC       THEN 'data_analyst'
# MAGIC       ELSE role_family
# MAGIC     END AS role_family
# MAGIC   FROM con_familia
# MAGIC ),
# MAGIC lead_hits AS (
# MAGIC   SELECT
# MAGIC     p.job_id,
# MAGIC     lower(p.job_description) RLIKE r'databricks|pipeline|pyspark|\bspark\b|\betl\b|\belt\b|data lake|lakehouse' AS hit_de,
# MAGIC     (
# MAGIC       CAST(lower(p.job_description) RLIKE r'\bllm\b' AS INT)
# MAGIC       + CAST(lower(p.job_description) RLIKE r'\bgenai\b' AS INT)
# MAGIC       + CAST(lower(p.job_description) RLIKE r'generative' AS INT)
# MAGIC       + CAST(lower(p.job_description) RLIKE r'\brag\b' AS INT)
# MAGIC       + CAST(lower(p.job_description) RLIKE r'\bagente\b' AS INT)
# MAGIC       + CAST(lower(p.job_description) RLIKE r'\bagents?\b' AS INT)
# MAGIC       + CAST(lower(p.job_description) RLIKE r'\bnlp\b' AS INT)
# MAGIC       + CAST(lower(p.job_description) RLIKE r'\bbedrock\b' AS INT)
# MAGIC       + CAST(lower(p.job_description) RLIKE r'\bopenai\b' AS INT)
# MAGIC     ) AS ai_hits
# MAGIC   FROM post_da p
# MAGIC   WHERE p.role_family = 'data_leadership'
# MAGIC     AND p.t RLIKE r'\blead\b'
# MAGIC )
# MAGIC SELECT
# MAGIC   p.job_id,
# MAGIC   p.job_title,
# MAGIC   p.search_role,
# MAGIC   p.t,
# MAGIC   p.h,
# MAGIC   CASE
# MAGIC     WHEN l.job_id IS NOT NULL AND (l.hit_de OR l.ai_hits >= 2) THEN 'descripcion_skills'
# MAGIC     ELSE p.fuente_rol
# MAGIC   END AS fuente_rol,
# MAGIC   CASE
# MAGIC     WHEN l.job_id IS NOT NULL AND (l.hit_de OR l.ai_hits >= 2) THEN
# MAGIC       filter(array(
# MAGIC         CASE WHEN l.hit_de THEN 'data_engineer' END,
# MAGIC         CASE WHEN l.ai_hits >= 2 THEN 'ai_engineer' END
# MAGIC       ), x -> x IS NOT NULL)
# MAGIC     ELSE p.roles_detectados
# MAGIC   END AS roles_detectados,
# MAGIC   CASE
# MAGIC     WHEN l.job_id IS NOT NULL AND (l.hit_de OR l.ai_hits >= 2)
# MAGIC       THEN CAST(l.hit_de AS INT) + CASE WHEN l.ai_hits >= 2 THEN 1 ELSE 0 END
# MAGIC     ELSE p.n_roles
# MAGIC   END AS n_roles,
# MAGIC   CASE
# MAGIC     WHEN l.job_id IS NOT NULL AND l.hit_de AND l.ai_hits >= 2 THEN 'data_engineer+ai_engineer'
# MAGIC     WHEN l.job_id IS NOT NULL AND l.hit_de THEN 'data_engineer'
# MAGIC     WHEN l.job_id IS NOT NULL AND l.ai_hits >= 2 THEN 'ai_engineer'
# MAGIC     ELSE p.role_family
# MAGIC   END AS role_family,
# MAGIC   CASE
# MAGIC     WHEN l.job_id IS NOT NULL AND (l.hit_de OR l.ai_hits >= 2)
# MAGIC       THEN (CAST(l.hit_de AS INT) + CASE WHEN l.ai_hits >= 2 THEN 1 ELSE 0 END) > 1
# MAGIC     ELSE p.n_roles > 1
# MAGIC   END AS es_ambiguo
# MAGIC FROM post_da p
# MAGIC LEFT JOIN lead_hits l ON l.job_id = p.job_id;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TEMP VIEW datos_validados_explosionados AS
# MAGIC SELECT
# MAGIC     v.job_id,
# MAGIC     v.job_title,
# MAGIC     v.search_role,
# MAGIC     r.rol_detectado,
# MAGIC     v.es_ambiguo,
# MAGIC     v.fuente_rol,
# MAGIC     v.role_family
# MAGIC FROM Validacion_datos v
# MAGIC LATERAL VIEW explode(
# MAGIC   CASE WHEN size(v.roles_detectados) > 0 THEN v.roles_detectados
# MAGIC        ELSE array(v.role_family) END
# MAGIC ) r AS rol_detectado;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TEMP VIEW source_data AS
# MAGIC SELECT
# MAGIC     d.job_id,
# MAGIC     d.employer_name,
# MAGIC     d.job_publisher,
# MAGIC     d.job_apply_link,
# MAGIC     d.job_description,
# MAGIC     d.job_is_remote,
# MAGIC     d.job_posted_at,
# MAGIC     current_date() AS actual_date,
# MAGIC     upper(d.search_country) AS job_country,
# MAGIC     coalesce(d.job_min_salary, CAST(d.job_salary AS DOUBLE)) AS job_min_salary,
# MAGIC     coalesce(d.job_max_salary, CAST(d.job_salary AS DOUBLE)) AS job_max_salary,
# MAGIC     d.job_salary_string,
# MAGIC     d.search_role,
# MAGIC     e.rol_detectado,
# MAGIC     e.es_ambiguo
# MAGIC FROM bronze_dedup d
# MAGIC INNER JOIN datos_validados_explosionados e
# MAGIC   ON e.job_id = d.job_id;

# COMMAND ----------

# MAGIC %sql
# MAGIC MERGE INTO jobs.silver.jobs_silver AS target
# MAGIC USING source_data AS source
# MAGIC ON source.job_id = target.job_id
# MAGIC AND source.rol_detectado = target.rol_detectado
# MAGIC WHEN NOT MATCHED THEN
# MAGIC   INSERT (
# MAGIC     job_id,
# MAGIC     employer_name,
# MAGIC     job_publisher,
# MAGIC     job_apply_link,
# MAGIC     job_description,
# MAGIC     job_is_remote,
# MAGIC     job_posted_at,
# MAGIC     actual_date,
# MAGIC     job_country,
# MAGIC     job_min_salary,
# MAGIC     job_max_salary,
# MAGIC     job_salary_string,
# MAGIC     search_role,
# MAGIC     rol_detectado,
# MAGIC     es_ambiguo
# MAGIC   )
# MAGIC   VALUES (
# MAGIC     source.job_id,
# MAGIC     source.employer_name,
# MAGIC     source.job_publisher,
# MAGIC     source.job_apply_link,
# MAGIC     source.job_description,
# MAGIC     source.job_is_remote,
# MAGIC     source.job_posted_at,
# MAGIC     source.actual_date,
# MAGIC     source.job_country,
# MAGIC     source.job_min_salary,
# MAGIC     source.job_max_salary,
# MAGIC     source.job_salary_string,
# MAGIC     source.search_role,
# MAGIC     source.rol_detectado,
# MAGIC     source.es_ambiguo
# MAGIC   );

# COMMAND ----------

# MAGIC %sql
# MAGIC select rol_detectado, count(*)
# MAGIC from jobs.silver.jobs_silver
# MAGIC group by 1

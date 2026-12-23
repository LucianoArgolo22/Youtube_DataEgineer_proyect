# ¿La IA está matando al Data Engineer? — Proyecto end-to-end

## Contexto
Proyecto de portfolio construido en vivo para YouTube (canal de Luciano Argolo, Datadventure).
Nace de un comentario (docs/comentario_maateeee.png): "el problema es crear un proyecto
end-to-end: buscar un problema, encontrar los datos, crear el pipeline, la correcta carga".
El video enseña el PENSAMIENTO de ingeniero de datos: cada decisión se justifica con una pregunta.

## Pregunta de negocio
¿La IA está reduciendo el interés y la demanda de Data Engineers, o es solo ruido?
Sub-preguntas:
1. ¿Qué busca la gente? (Google Trends)
2. ¿Qué piden las empresas en EE.UU.? (Hacker News "Who is hiring")
3. ¿Qué piden las empresas en Brasil, el mercado tech más grande de LatAm? (JSearch)

## Fuentes
| Fuente | Endpoint | Historia | Notas |
|---|---|---|---|
| Google Trends | CSV en Volume de Databricks (bronze) | mensual, 2004/2008 a hoy | Ver D05. Export manual. Escala relativa 0-100, NO comparable entre archivos. "Forward deployed engineer" cargado como Tema (≠ Término). Dic-2026 incompleto. |
| HN Who is hiring | `https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=100&page=N` → filtrar título "Who is hiring?" ; ofertas: `https://hn.algolia.com/api/v1/items/{id}` (children de primer nivel = 1 oferta) | mensual desde 2011 | Sin auth. Excluir "Who wants to be hired" y "Freelancer". Sesgo: EE.UU./tech. |
| JSearch (RapidAPI) | `GET https://jsearch.p.rapidapi.com/search-v2?query={q}&country={cc}&num_pages=1&cursor={c}` ; headers `x-rapidapi-key`, `x-rapidapi-host: jsearch.p.rapidapi.com` (OJO: `/search` da 404) | SIN historia: solo activas | Ver D06/D07/D08/D09. País inicial: Brasil (ver D08). Respuesta: data.jobs (35 campos: job_id, job_title, employer_name, job_publisher, job_posted_at_datetime_utc, job_min/max_salary, job_salary_period, job_is_remote, job_country, job_description...) + data.cursor. Salarios en moneda local; hay encoding roto en títulos → limpiar en silver. |

Descartadas: Stack Overflow y Wikipedia (fuera de foco), Indeed Hiring Lab (no cubre LatAm),
LinkedIn/Computrabajo/Bumeran (sin API pública; scrapear viola ToS), Adzuna (requiere key; fuera de v1),
Get on Board (reemplazada por JSearch (D06)).

## Decisiones de arquitectura
Formato: decisión — qué se descartó — por qué. Máximo 40.

**D01 — Ingesta: todo desde API.**
Descarté: CSV exportados a mano.
Por qué: un pipeline que depende de que alguien baje un archivo no es un pipeline.

**D02 — Plataforma: Databricks (Free Edition) para todo** — ingesta desde las APIs, almacenamiento, transformación y orquestación.
Descarté: Python local + DuckDB.
Por qué: es lo que pide el mercado y todo queda en un solo lugar.
Riesgo abierto: Free Edition restringe la salida a internet a "un conjunto limitado de dominios confiables" (docs oficiales). Se valida con un test de conectividad antes de construir bronze.

**D03 — Medallion construido capa a capa.**
Descarté: construir todo de una.
Por qué: se valida cada capa antes de pasar a la siguiente; no se construye sobre algo roto.

**D04 — Gold se decide después de silver.**
Pregunta que la define: ¿silver ya responde la pregunta de negocio o hace falta una tabla de métricas aparte? Si no hace falta, no se crea.

**D05 — Excepción: Google Trends entra como CSV subido a un Volume de Databricks (bronze).**
Descarté: pytrends (no oficial, Google bloquea IPs de nube) y la API oficial (alfa, acceso por solicitud).
Por qué: no hay API abierta. Es la única carga manual y se documenta como tal.

**D06 — Latinoamérica: JSearch (RapidAPI, agrega Google for Jobs) en lugar de Get on Board.**
Descarté: Get on Board (solo su propio portal) y usar el MCP de RapidAPI dentro del pipeline.
Por qué: JSearch junta LinkedIn, Bumeran, JobLeads y otros portales con filtro por país. El MCP sirve para explorar la API desde Cursor; el pipeline llama directo al REST.
Límites: plan gratis = 200 requests/mes, 10 ofertas por request; sin historia (solo ofertas activas). Las ofertas de LinkedIn llegan por un intermediario: no scrapeamos.
Consecuencia: foto semanal; alcance y presupuesto en D08–D09.

**D07 — Secretos: la API key de RapidAPI vive en un secret scope de Databricks.**
Descarté: key en el código, en el repo o en el notebook.
Por qué: el repo es público y el proyecto se graba en video.

**D08 — País inicial: Brasil.** Se expande a México, Colombia y Argentina si hace falta.
Descarté: arrancar con varios países.
Por qué: validar con uno antes de multiplicar (mismo criterio que D03); más requests por búsqueda = muestra más sólida.
Cómo se expande: países y roles viven en `config/fuentes.json`; sumar un país no toca código.

**D09 — Presupuesto JSearch: foto semanal, 4 páginas por rol, date_posted=week, 5 roles en Brasil ≈ 86 requests/mes de 200.**
Roles: data_engineer, data_analyst, data_scientist, ai_engineer, forward_deployed_engineer.
Descarté: foto diaria y varios países (no entran en el plan gratis).
Por qué: mide el flujo de ofertas nuevas y arma la historia sola. JSearch no devuelve el total de ofertas: el VOLUMEN lo miden HN y Trends; JSearch mide CÓMO son las ofertas.

**D10 — Criterio de comparación v1: skills pedidas por rol y su solapamiento.**
Métrica 1: % de ofertas de cada rol que menciona cada skill (diccionario con sinónimos en portugués, límites de palabra).
Métrica 2: % de ofertas de AI Engineer que piden la base de un DE (SQL + Python + alguna nube).
Descarté para v1 (backlog): salario en USD (requiere tipo de cambio), % junior, remoto/inglés, quién contrata, duración de la oferta.
Idioma de búsqueda: inglés (`data engineer`). Test en Brasil, `date_posted=week`, `num_pages=1`: A `engenheiro de dados` → status 200, 0 ofertas; B `data engineer` → status 200, 1 oferta, título relevante (`Engenheiro de Dados Sênior`). Solapamiento de `job_id`: 0. El inglés cubrió el único resultado relevante; el portugués no trajo nada esa semana. Queda inglés en v1 (muestra chica: 1 vs 0).

## Arquitectura (medallion)
fuente → bronze (JSON crudo tal cual llega, particionado por fuente/fecha)
       → silver (tablas limpias y tipadas en Databricks)
       → gold (solo si hace falta, ver D04)
       → consumo (gráficos PNG + README)

Layout de código y almacenamiento en Databricks: a definir capa a capa.

## Reglas de carga (lo que separa un junior de alguien contratable)
- Incremental: HN guarda los IDs de hilos ya procesados; solo baja los nuevos.
- Historia construida: JSearch no guarda historia → foto semanal en bronze (`snapshot_date=YYYY-MM-DD`). Desde la foto se infiere cuándo aparece y desaparece cada oferta.
- Idempotente: correr dos veces no duplica (clave: thread_id+comment_id en HN; job_id + snapshot_date en JSearch).
- Bronze inmutable: nunca se edita, se reprocesa silver/gold desde bronze.
- Calidad: marcar meses incompletos, contar nulos/comentarios borrados, loggear requests fallidos con reintento.
- Rate limits: sleep entre requests, User-Agent identificable.
- Presupuesto de requests: loggear x-ratelimit-requests-remaining en cada llamada y frenar si baja de 20.
- Cron: semanal para JSearch; mensual para el resto.

## Métricas gold
- HN: % de ofertas por mes que mencionan "data engineer" | "AI"/"LLM"/"machine learning" | ambos. Regex con límites de palabra (falsos positivos).
- JSearch (Brasil, ver D08/D10): % de ofertas de cada rol que menciona cada skill (diccionario con sinónimos en portugués, límites de palabra); % de ofertas de AI Engineer que piden la base de un DE (SQL + Python + alguna nube). Backlog: salario en USD, % junior, remoto/inglés, quién contrata, duración de la oferta.
- JSearch histórico parcial: ofertas por mes según job_posted_at_datetime_utc — CON SESGO DE SUPERVIVENCIA (solo se ven las que siguen activas). Mostrarlo como trampa, no como tendencia. El volumen de mercado lo miden HN y Trends (D09); JSearch mide cómo son las ofertas (D10).
- Trends: series tal cual + ratio ai engineer / data engineer.

## Orden de construcción (= orden del video)
1. Pregunta de negocio y diagrama (antes de codear).
2. Test de conectividad: ¿el cómputo de Databricks llega a las APIs (incl. jsearch.p.rapidapi.com)? Si no, se redefine D02.
3. Pipeline mínimo de punta a punta con UNA fuente (HN): bronze → silver → gold → 1 gráfico.
4. Sumar JSearch (foto semanal).
5. Carga incremental e idempotencia (demostrar corriéndolo dos veces).
6. Trends + la trampa del sesgo de supervivencia.
7. README con diagrama, decisiones, trade-offs y conclusiones; job programado en Databricks (semanal para JSearch, mensual para el resto).

## No hacer
- No scrapear LinkedIn ni bolsas sin API (viola sus ToS).
- No agregar herramientas sin una razón (sin herramientas fuera de Databricks en v1).
- No sacar conclusiones causales: "coincide con" ≠ "causado por".

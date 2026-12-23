# ¿La IA está matando al Data Engineer? — Proyecto end-to-end

## Contexto
Proyecto de portfolio construido en vivo para YouTube (canal de Luciano Argolo, Datadventure).
Nace de un comentario (docs/comentario_maateeee.png): "el problema es crear un proyecto
end-to-end: buscar un problema, encontrar los datos, crear el pipeline, la correcta carga".
El video enseña el PENSAMIENTO de ingeniero de datos: cada decisión se justifica con una pregunta.

## Pregunta de negocio
¿Qué piden hoy las empresas a cada rol de datos e IA, y el interés de la gente acompaña?
Sub-preguntas:
1. ¿Qué busca la gente? (Google Trends, histórico)
2. ¿Qué piden las empresas en Brasil, el mercado tech más grande de LatAm? (JSearch, desde hoy)
Límite: no hay serie histórica de demanda; la construyen las fotos semanales de JSearch desde dic-2026.

## Fuentes
| Fuente | Endpoint | Historia | Notas |
|---|---|---|---|
| Google Trends | CSV en Volume de Databricks (bronze): `/Volumes/workspace/ia_vs_de/raw/trends/ingested_date=YYYY-MM-DD/` | mensual, 2004/2008 a hoy | Ver D05. Export manual. Escala relativa 0-100, NO comparable entre archivos. "Forward deployed engineer" cargado como Tema (≠ Término). Dic-2026 incompleto. |
| JSearch (RapidAPI) | `GET https://jsearch.p.rapidapi.com/search-v2?query={q}&country={cc}&date_posted=week&num_pages=1&cursor={c}` ; headers `x-rapidapi-key`, `x-rapidapi-host: jsearch.p.rapidapi.com` (OJO: `/search` da 404) | SIN historia: solo activas; la serie la arman las fotos semanales | Ver D06/D07/D08/D09/D10. País: Brasil (ver D08). Bronze: `/Volumes/workspace/ia_vs_de/raw/jsearch/snapshot_date=YYYY-MM-DD/`. Respuesta: data.jobs (35 campos: job_id, job_title, employer_name, job_publisher, job_posted_at_datetime_utc, job_description...) + data.cursor. Métricas v1: skills por rol y solapamiento (D10). Backlog: salario, remoto, portal. Encoding roto en títulos → limpiar en silver. |

Descartadas: Stack Overflow y Wikipedia (fuera de foco), Indeed Hiring Lab (no cubre LatAm),
LinkedIn/Computrabajo/Bumeran (sin API pública; scrapear viola ToS), Adzuna (requiere key; fuera de v1),
Get on Board (reemplazada por JSearch (D06)),
Hacker News Who is hiring (no aporta información de valor para la pregunta (sesgo EE.UU./tech)).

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

**D09 — Presupuesto JSearch: foto semanal, date_posted=week, 5 roles en Brasil, ≤ ~90 requests/mes de 200.**
Roles: data_engineer, data_analyst, data_scientist, ai_engineer, forward_deployed_engineer.
Páginas: 2 por idioma, ambos idiomas (ver D10). 5 roles × 2 idiomas × 2 páginas × ~4,3 semanas ≈ 86/mes.
Descarté: foto diaria y varios países (no entran en el plan gratis).
Por qué: mide el flujo de ofertas nuevas y arma la historia sola. JSearch no devuelve el total de ofertas: mide CÓMO son las ofertas, no cuántas hay.
Idempotencia: si la foto (fecha, rol, idioma, página) ya está en bronze, no se vuelve a pedir → re-correr no gasta presupuesto.

**D10 — Criterio de comparación v1: skills pedidas por rol y su solapamiento.**
Métrica 1: % de ofertas de cada rol que menciona cada skill (diccionario con sinónimos en portugués, límites de palabra).
Métrica 2: % de ofertas de AI Engineer que piden la base de un DE (SQL + Python + alguna nube).
Descarté para v1 (backlog): salario en USD (requiere tipo de cambio), % junior, remoto/inglés, quién contrata, duración de la oferta.
Idioma de búsqueda: ambos (`engenheiro de dados no Brasil` y `data engineer in brazil`), deduplicando por `job_id`. Test en Brasil, `country=br`, `date_posted=week`, `num_pages=1`: A `engenheiro de dados no Brasil` → status 200, remaining 186, 1 oferta, 1 título relevante; B `data engineer in brazil` → status 200, remaining 185, 10 ofertas, 10 títulos relevantes. Solapamiento de `job_id`: 0. Unión de relevantes: 11. El inglés cubre 10/11 y el portugués 1/11; cada idioma trae ofertas que el otro no trae. Quedan ambos idiomas, 2 páginas (5 roles × 2 idiomas × 2 páginas × ~4,3 semanas ≈ 86/mes). Las queries incluyen la ubicación en el texto (ej. "data engineer in brazil"): sin ella JSearch devuelve casi nada aunque se pase country=br.

**D11 — Hacker News fuera.**
Descarté: HN Who is hiring.
Por qué: no aporta información de valor para Brasil/LatAm. Costo: se pierde la única serie histórica de demanda (desde 2011).

## Arquitectura (medallion)
fuente → bronze (JSON crudo tal cual llega, particionado por fuente/fecha)
       → silver (tablas limpias y tipadas en Databricks)
       → gold (solo si hace falta, ver D04)
       → consumo (gráficos PNG + README)

Bronze en Databricks: Unity Catalog `workspace.ia_vs_de`, Volume `raw`.
- JSearch: `/Volumes/workspace/ia_vs_de/raw/jsearch/snapshot_date=YYYY-MM-DD/`
- Trends: `/Volumes/workspace/ia_vs_de/raw/trends/ingested_date=YYYY-MM-DD/`

Layout de código: a definir capa a capa.

## Reglas de carga (lo que separa un junior de alguien contratable)
- Incremental: cada foto semanal de JSearch es un snapshot nuevo; no se reescribe bronze.
- Historia construida: JSearch no guarda historia → foto semanal en bronze (`snapshot_date=YYYY-MM-DD`). Desde la foto se infiere cuándo aparece y desaparece cada oferta.
- Idempotente: correr dos veces no duplica (clave: job_id + snapshot_date en JSearch). Si la foto (fecha, rol, idioma, página) ya está en bronze, no se vuelve a pedir (D09).
- Bronze inmutable: nunca se edita, se reprocesa silver/gold desde bronze.
- Calidad: marcar meses incompletos, contar nulos, loggear requests fallidos con reintento.
- Rate limits: sleep entre requests, User-Agent identificable.
- Presupuesto de requests: loggear x-ratelimit-requests-remaining en cada llamada y frenar si baja de 20.
- Cron: semanal para JSearch; mensual para el resto.

## Métricas gold
- JSearch (Brasil, ver D08/D10): % de ofertas de cada rol que menciona cada skill (diccionario con sinónimos en portugués, límites de palabra); % de ofertas de AI Engineer que piden la base de un DE (SQL + Python + alguna nube). Backlog: salario en USD, % junior, remoto/inglés, quién contrata, duración de la oferta.
- JSearch histórico parcial: ofertas por mes según job_posted_at_datetime_utc — CON SESGO DE SUPERVIVENCIA (solo se ven las que siguen activas). Mostrarlo como trampa, no como tendencia. JSearch mide cómo son las ofertas (D10), no cuántas hay (D09).
- Trends: series tal cual + ratio ai engineer / data engineer.

## Orden de construcción (= orden del video)
1. Pregunta de negocio y diagrama (antes de codear).
2. Test de conectividad: ¿el cómputo de Databricks llega a las APIs (incl. jsearch.p.rapidapi.com)? Si no, se redefine D02.
3. Pipeline mínimo de punta a punta con UNA fuente (JSearch, foto semanal): bronze → silver → gold → 1 gráfico.
4. Carga incremental e idempotencia (demostrar corriéndolo dos veces).
5. Trends + la trampa del sesgo de supervivencia.
6. README con diagrama, decisiones, trade-offs y conclusiones; job programado en Databricks (semanal para JSearch, mensual para el resto).

## No hacer
- No scrapear LinkedIn ni bolsas sin API (viola sus ToS).
- No agregar herramientas sin una razón (sin herramientas fuera de Databricks en v1).
- No sacar conclusiones causales: "coincide con" ≠ "causado por".

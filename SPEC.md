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
3. ¿Qué piden y cuánto pagan las empresas en Latinoamérica? (Get on Board)

## Fuentes
| Fuente | Endpoint | Historia | Notas |
|---|---|---|---|
| Google Trends | data/manual/trends_youtube.csv, trends_web.csv | mensual, 2004/2008 a hoy | Export manual. Escala relativa 0-100, NO comparable entre archivos. "Forward deployed engineer" cargado como Tema (≠ Término). Dic-2026 incompleto. |
| HN Who is hiring | `https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=100&page=N` → filtrar título "Who is hiring?" ; ofertas: `https://hn.algolia.com/api/v1/items/{id}` (children de primer nivel = 1 oferta) | mensual desde 2011 | Sin auth. Excluir "Who wants to be hired" y "Freelancer". Sesgo: EE.UU./tech. |
| Get on Board | `https://www.getonbrd.com/api/v0/categories/{cat}/jobs?per_page=100&page=N` ; cats: data-science-analytics, machine-learning-ai, programming | SIN historia: solo ofertas activas | Sin auth. Trae min/max_salary, published_at (unix), applications_count, seniority, remote. La categoría de la plataforma es ruidosa (ej. un PHP dev en ML & AI) → clasificar con reglas propias sobre título/descripción. |

Descartadas: Stack Overflow y Wikipedia (fuera de foco), Indeed Hiring Lab (no cubre LatAm),
LinkedIn/Computrabajo/Bumeran (sin API pública; scrapear viola ToS), Adzuna (requiere key; fuera de v1).

## Stack (decisión cerrada)
- Python 3.11+, `requests`, `duckdb`, `pandas`, `matplotlib`.
- Almacenamiento local: archivos + DuckDB. Sin cloud: que cualquiera lo pueda clonar y correr.
- Orquestación: al final, GitHub Actions con cron (diario para Get on Board, mensual para el resto).

## Arquitectura (medallion)
fuente → bronze (JSON crudo tal cual llega, particionado por fuente/fecha)
       → silver (tablas limpias y tipadas en DuckDB)
       → gold (métricas listas para graficar)
       → consumo (gráficos PNG + README)

```
src/ingest/{hn,getonboard,trends}.py
src/transform/silver.py
src/transform/gold.py
src/viz/charts.py
data/bronze/  data/manual/  warehouse.duckdb
```

## Reglas de carga (lo que separa un junior de alguien contratable)
- Incremental: HN guarda los IDs de hilos ya procesados; solo baja los nuevos.
- Historia construida: Get on Board no guarda historia → foto diaria en bronze (`data/bronze/getonboard/snapshot_date=YYYY-MM-DD/`). Desde la foto se infiere cuándo aparece y desaparece cada oferta.
- Idempotente: correr dos veces no duplica (clave: thread_id+comment_id en HN; job_id+snapshot_date en Get on Board).
- Bronze inmutable: nunca se edita, se reprocesa silver/gold desde bronze.
- Calidad: marcar meses incompletos, contar nulos/comentarios borrados, loggear requests fallidos con reintento.
- Rate limits: sleep entre requests, User-Agent identificable.

## Métricas gold
- HN: % de ofertas por mes que mencionan "data engineer" | "AI"/"LLM"/"machine learning" | ambos. Regex con límites de palabra (falsos positivos).
- Get on Board: ofertas activas por rol (DE / IA / otros), salario mediano, postulantes por oferta, días que una oferta sigue activa.
- Get on Board histórico parcial: ofertas por mes según published_at — CON SESGO DE SUPERVIVENCIA (solo se ven las que siguen activas; la más vieja es de oct-2025). Mostrarlo como trampa, no como tendencia.
- Trends: series tal cual + ratio ai engineer / data engineer.

## Orden de construcción (= orden del video)
1. Pregunta de negocio y diagrama (antes de codear).
2. Pipeline mínimo de punta a punta con UNA fuente (HN): bronze → silver → gold → 1 gráfico.
3. Sumar Get on Board (foto diaria).
4. Carga incremental e idempotencia (demostrar corriéndolo dos veces).
5. Trends + la trampa del sesgo de supervivencia.
6. README con diagrama, decisiones, trade-offs y conclusiones; cron en GitHub Actions.

## No hacer
- No scrapear LinkedIn ni bolsas sin API (viola sus ToS).
- No agregar herramientas sin una razón (sin Airflow, Spark ni cloud en v1).
- No sacar conclusiones causales: "coincide con" ≠ "causado por".

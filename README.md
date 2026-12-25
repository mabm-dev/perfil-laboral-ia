# PerfilLaboralIA

PerfilLaboralIA es una aplicacion web para ayudar a personas a mejorar su perfil laboral: subir sus CVs en PDF, gestionar candidaturas, buscar ofertas publicas de forma legal, comparar versiones de CV, calcular la compatibilidad CV-oferta y generar resumen profesional, carta de presentacion y preguntas de entrevista adaptados a cada puesto.

## Funcionalidades actuales

- Registro, inicio de sesion y rutas protegidas con tokens (**Laravel Sanctum**).
- Interfaz moderna en tema oscuro con navegacion comun (`Panel`, `Ofertas`, `CVs`, `Analisis`, `Salir`).
- Subida, listado y borrado de CVs en PDF.
- Gestion de ofertas y candidaturas con estado (`Guardada`, `Postulada`, `Entrevista`, `Oferta recibida`, `Descartada`), **fecha de postulacion** (con aviso automatico **`Sin respuesta`** tras 7 dias), notas, busqueda local y filtros por estado.
- Buscador legal de ofertas publicas con **Arbeitnow** y **Remotive** (sin clave ni scraping, cache de 10 minutos, atribucion y enlace al original).
- Analisis de compatibilidad CV-oferta con **FastAPI + pypdf**, barra de progreso visual por porcentaje, etiqueta de fuente y catalogo local de habilidades (con respaldo por palabras clave).
- **Comparador de CVs** (`POST /api/v1/analyses/compare`): ranking instantaneo de todos tus CVs contra una oferta, sin coste de API.
- Generador de **resumen profesional**, **carta de presentacion** y **preguntas de entrevista** guardados en base de datos, con copiado (`¡Copiado!`) y descarga en **`.txt`** y **`.pdf`** (`fpdf2`), usando prioridad automatica:
  1. **OpenRouter** (`deepseek/deepseek-v4.1-flash-1017`, `reasoning: none`, `provider.sort: price`).
  2. **LLM local** (**LM Studio** u **Ollama**) en `127.0.0.1` / `localhost`.
  3. **Reglas y plantillas locales** (100% gratis, sin conexion).
- Panel principal con metricas (CVs, ofertas, analisis, compatibilidad media, conteo por estado) y consumo de la clave en OpenRouter (`hoy`, `total`, `restante`).
- Datos demo idempotentes con `DemoSeeder` (`demo@perfillaboralia.local` / `12345678`).
- Integracion continua con **GitHub Actions** (`phpunit`, `pytest`, `vite build`).

## Tecnologias

- **React + Vite:** interfaz de usuario.
- **Laravel 13:** API REST `/api/v1`, autenticacion Sanctum, logica de negocio y seguimiento.
- **Python + FastAPI + pypdf + fpdf2:** lectura/generacion de PDF, analisis y conexion opcional con OpenRouter / LLM local.
- **PostgreSQL 16 / Redis 7** (via Docker Compose) o SQLite para desarrollo local rapido.
- **Node.js:** reservado para notificaciones en tiempo real (`realtime/`).

## Estructura

```text
perfil-laboral-ia/
  .github/        Workflow de CI (GitHub Actions)
  frontend/       Aplicacion React + Vite
  backend/        API Laravel 13 (/api/v1)
  ai-service/     Servicio FastAPI (PDF, analisis, OpenRouter y LLM local)
  realtime/       Servicio Node.js para tiempo real (fase posterior)
  docker/         Configuracion auxiliar de Docker
  docs/           Documentacion del proyecto
```

## Endpoints principales (`/api/v1`)

- `POST /register`, `POST /login`, `GET /me`
- `GET /stats`, `GET /ai-usage`
- `GET /job-search?q=...&source=all|arbeitnow|remotive` (Arbeitnow + Remotive)
- `GET|POST /offers`, `GET|PUT|PATCH|DELETE /offers/{id}`
- `GET|POST /cvs`, `GET|DELETE /cvs/{id}`
- `GET|POST /analyses`, `GET|DELETE /analyses/{id}`, `POST /analyses/compare`
- `POST /analyses/{id}/document`, `GET /analyses/{id}/document/{type}/pdf`

Servicio Python (`http://127.0.0.1:8001`):

- `GET /health`, `GET /llm-status`, `GET /llm-usage`
- `POST /extract-text`, `POST /analyze`, `POST /analyze-pdf`
- `POST /generate-document`, `POST /export-pdf`

## Puesta en marcha

Requisitos: PHP 8.3+, Composer, Node.js, Python 3.12+ (y Docker opcional para PostgreSQL 16 / Redis 7).

1. Clonar el repositorio y preparar variables de entorno:
   - `cp backend/.env.example backend/.env` (configurar `DB_CONNECTION` y `AI_SERVICE_URL=http://127.0.0.1:8001`).
   - Opcional (Docker): `cp .env.example .env` y `docker compose up -d`.
   - Opcional (OpenRouter): `cp ai-service/.env.example ai-service/.env` y rellenar `OPENROUTER_API_KEY`.
2. Backend (`backend/`):
   - `composer install && php artisan key:generate && php artisan migrate && php artisan db:seed && php artisan serve`
3. Frontend (`frontend/`):
   - `npm install && npm run dev`
4. Servicio de analisis (`ai-service/`):
   - `python -m venv .venv`, activar `.venv`, instalar `pip install -r requirements.txt` y arrancar `uvicorn main:app --port 8001`.

## Pruebas

- Backend: `cd backend && php artisan test`
- Servicio de analisis: `cd ai-service && pytest -v`
- Frontend: `cd frontend && npm run build`

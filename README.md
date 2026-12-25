# PerfilLaboralIA

PerfilLaboralIA es una aplicacion web para ayudar a personas a mejorar su perfil laboral con analisis automatizado **100% local y gratuito** (sin APIs externas de pago).

Permite subir un CV en PDF, guardar ofertas de trabajo con estado y notas de seguimiento, obtener un porcentaje de compatibilidad con habilidades detectadas/faltantes y recibir recomendaciones concretas para mejorar la candidatura.

## Funcionalidades actuales

- Registro, inicio de sesion y rutas protegidas con tokens (**Laravel Sanctum**).
- Subida, listado y borrado de CVs en PDF.
- Gestion de ofertas y candidaturas con estado (`Guardada`, `Postulada`, `Entrevista`, `Oferta recibida`, `Descartada`) y notas de seguimiento.
- Analisis de compatibilidad CV-oferta usando **FastAPI + pypdf** y catalogo local de habilidades (con respaldo por palabras clave).
- Soporte opcional para recomendaciones con **LLM local gratuito** (**LM Studio** u **Ollama**) restringido a hosts locales (`127.0.0.1` / `localhost`). Si no esta activo, usa reglas locales automaticamente.
- Panel principal con metricas (CVs, ofertas, analisis, compatibilidad media y conteo por estado).

## Tecnologias

- **React + Vite:** interfaz de usuario.
- **Laravel 13:** API REST `/api/v1`, autenticacion Sanctum, logica de negocio y seguimiento.
- **Python + FastAPI + pypdf:** lectura de PDF, extraccion de texto y motor de analisis local.
- **PostgreSQL 16 / Redis 7** (via Docker Compose) o SQLite para pruebas locales rapidas.
- **Node.js:** reservado para notificaciones en tiempo real (`realtime/`).

## Estructura

```text
perfil-laboral-ia/
  frontend/       Aplicacion React + Vite
  backend/        API Laravel 13 (/api/v1)
  ai-service/     Servicio FastAPI (extraccion PDF, analisis y LLM local opcional)
  realtime/       Servicio Node.js para tiempo real (fase posterior)
  docker/         Configuracion auxiliar de Docker
  docs/           Documentacion del proyecto
```

## Endpoints principales (`/api/v1`)

- `POST /register`, `POST /login`, `GET /me`
- `GET /stats`
- `GET|POST /offers`, `GET|PUT|PATCH|DELETE /offers/{id}`
- `GET|POST /cvs`, `GET|DELETE /cvs/{id}`
- `GET|POST /analyses`, `GET|DELETE /analyses/{id}`

Servicio Python (`http://127.0.0.1:8001`):

- `GET /health`, `GET /llm-status`
- `POST /extract-text`, `POST /analyze`, `POST /analyze-pdf`

## Puesta en marcha

Requisitos: PHP 8.3+, Composer, Node.js, Python 3.12+ (y Docker opcional para PostgreSQL 16 / Redis 7).

1. Clonar el repositorio y preparar variables de entorno:
   - `cp backend/.env.example backend/.env` (configurar `DB_CONNECTION` y `AI_SERVICE_URL=http://127.0.0.1:8001`).
   - Opcional (Docker): `cp .env.example .env` y `docker compose up -d`.
2. Backend (`backend/`):
   - `composer install && php artisan key:generate && php artisan migrate && php artisan serve`
3. Frontend (`frontend/`):
   - `npm install && npm run dev`
4. Servicio de analisis (`ai-service/`):
   - `python -m venv .venv`
   - Activar `.venv`, instalar `pip install -r requirements.txt` y arrancar `uvicorn main:app --reload --port 8001`
   - Opcional para LLM local: definir `LOCAL_LLM_URL` (p. ej. `http://127.0.0.1:1234/v1` o `http://127.0.0.1:11434/v1`) y `LOCAL_LLM_MODEL`.

## Pruebas

- Backend: `cd backend && php artisan test`
- Servicio de analisis: `cd ai-service && pytest -v`
- Frontend: `cd frontend && npm run build`

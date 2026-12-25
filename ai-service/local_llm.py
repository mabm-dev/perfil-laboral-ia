import os
import time
from urllib.parse import urlparse
import httpx

DEFAULT_OPENROUTER_URL = "https://openrouter.ai/api/v1"
DEFAULT_OPENROUTER_MODEL = "deepseek/deepseek-v4.1-flash-1017"
DEFAULT_LOCAL_URLS = (
    "http://127.0.0.1:1234/v1",   # LM Studio local
    "http://127.0.0.1:11434/v1",  # Ollama local
)

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
_USAGE_CACHE: dict = {"at": None, "data": None}
_USAGE_CACHE_SECONDS = 60.0


def _is_local_url(url: str) -> bool:
    """Restringe las llamadas sin clave a servidores locales."""
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and (parsed.hostname or "").lower() in LOCAL_HOSTS


def get_openrouter_config() -> tuple[str, str, str, str]:
    """Configuracion de OpenRouter (mismo patron que Toreto)."""
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    base_url = (os.getenv("OPENROUTER_BASE_URL", DEFAULT_OPENROUTER_URL).strip() or DEFAULT_OPENROUTER_URL).rstrip("/")
    model = os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL).strip() or DEFAULT_OPENROUTER_MODEL
    effort = os.getenv("OPENROUTER_REASONING_EFFORT", "none").strip() or "none"
    provider_sort = os.getenv("OPENROUTER_PROVIDER_SORT", "price").strip()
    return api_key, base_url, model, effort, provider_sort


def get_local_llm_config() -> tuple[str | None, str | None]:
    """Lee LOCAL_LLM_URL y LOCAL_LLM_MODEL del entorno si apuntan a un host local."""
    raw_url = os.getenv("LOCAL_LLM_URL", "").strip().rstrip("/")
    model = os.getenv("LOCAL_LLM_MODEL", "").strip() or None

    if raw_url and _is_local_url(raw_url):
        return raw_url, model

    return None, model


def check_local_llm_status() -> dict:
    """Comprueba estado de OpenRouter (sin exponer la clave) y de un LLM local."""
    api_key, or_url, or_model, _, _ = get_openrouter_config()
    configured_url, configured_model = get_local_llm_config()
    candidates = [configured_url] if configured_url else list(DEFAULT_LOCAL_URLS)

    local_available = False
    local_url = configured_url
    local_model = configured_model
    models: list[str] = []

    for base_url in candidates:
        if not base_url or not _is_local_url(base_url):
            continue
        try:
            response = httpx.get(f"{base_url}/models", timeout=1.5)
            if response.status_code == 200:
                payload = response.json()
                models = [m.get("id") for m in payload.get("data", []) if isinstance(m, dict) and m.get("id")]
                local_available = True
                local_url = base_url
                local_model = configured_model or (models[0] if models else None)
                break
        except Exception:
            continue

    return {
        "available": bool(api_key) or local_available,
        "provider": "openrouter" if api_key else ("local_llm" if local_available else "rules"),
        "openrouter_configured": bool(api_key),
        "openrouter_url": or_url,
        "openrouter_model": or_model if api_key else None,
        "url": local_url,
        "model": local_model,
        "models": models,
    }


def _build_prompt(
    cv_text: str,
    offer_text: str,
    match_percentage: int,
    detected_skills: list[str],
    missing_skills: list[str],
) -> str:
    return (
        "Eres un orientador laboral. Responde en espanol con exactamente 3 o 4 "
        "recomendaciones breves y accionables (una por linea, sin numeracion ni markdown) "
        "para mejorar este CV frente a la oferta.\n\n"
        f"Compatibilidad estimada: {match_percentage}%\n"
        f"Habilidades coincidentes: {', '.join(detected_skills) or 'ninguna'}\n"
        f"Habilidades faltantes: {', '.join(missing_skills) or 'ninguna'}\n\n"
        f"CV (extracto): {cv_text[:1800]}\n\n"
        f"Oferta (extracto): {offer_text[:1800]}"
    )


def _parse_tips(content: str) -> list[str] | None:
    lines = [line.strip(" -•*\t") for line in content.splitlines()]
    tips = [line for line in lines if len(line) >= 12]
    return tips[:5] or None


def generate_openrouter_recommendations(
    cv_text: str,
    offer_text: str,
    match_percentage: int,
    detected_skills: list[str],
    missing_skills: list[str],
) -> list[str] | None:
    """Genera recomendaciones con OpenRouter usando el mismo patron que Toreto."""
    api_key, base_url, model, effort, provider_sort = get_openrouter_config()
    if not api_key:
        return None

    prompt = _build_prompt(cv_text, offer_text, match_percentage, detected_skills, missing_skills)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 350,
    }
    if effort:
        payload["reasoning"] = {"effort": effort}
    if provider_sort:
        payload["provider"] = {"sort": provider_sort}

    try:
        response = httpx.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=25.0,
        )
        if response.status_code != 200:
            return None

        content = response.json()["choices"][0]["message"]["content"]
        return _parse_tips(content)
    except Exception:
        return None


def generate_local_recommendations(
    cv_text: str,
    offer_text: str,
    match_percentage: int,
    detected_skills: list[str],
    missing_skills: list[str],
) -> list[str] | None:
    """Genera recomendaciones con un LLM local (LM Studio/Ollama) si esta configurado y activo."""
    base_url, model = get_local_llm_config()
    if not base_url:
        return None

    status = check_local_llm_status()
    if not status.get("url"):
        return None

    selected_model = model or status.get("model")
    if not selected_model:
        return None

    prompt = _build_prompt(cv_text, offer_text, match_percentage, detected_skills, missing_skills)

    try:
        response = httpx.post(
            f"{base_url}/chat/completions",
            json={
                "model": selected_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 350,
            },
            timeout=25.0,
        )
        if response.status_code != 200:
            return None

        content = response.json()["choices"][0]["message"]["content"]
        return _parse_tips(content)
    except Exception:
        return None


def get_openrouter_usage(force: bool = False) -> dict:
    """Consulta el gasto de la clave en OpenRouter (mismo patron GET /key que Toreto)."""
    api_key, base_url, model, _, _ = get_openrouter_config()
    if not api_key:
        return {
            "available": False,
            "model": None,
            "usage_total": None,
            "usage_daily": None,
            "limit": None,
            "limit_remaining": None,
            "error": None,
        }

    now = time.monotonic()
    if not force and _USAGE_CACHE["at"] is not None and (now - _USAGE_CACHE["at"]) < _USAGE_CACHE_SECONDS:
        return _USAGE_CACHE["data"]

    try:
        response = httpx.get(
            f"{base_url}/key",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=5.0,
        )
        response.raise_for_status()
        payload = response.json().get("data", {})
        result = {
            "available": True,
            "model": model,
            "usage_total": float(payload.get("usage") or 0.0),
            "usage_daily": None if payload.get("usage_daily") is None else float(payload["usage_daily"]),
            "limit": None if payload.get("limit") is None else float(payload["limit"]),
            "limit_remaining": None if payload.get("limit_remaining") is None else float(payload["limit_remaining"]),
            "error": None,
        }
    except Exception:
        result = {
            "available": False,
            "model": model,
            "usage_total": None,
            "usage_daily": None,
            "limit": None,
            "limit_remaining": None,
            "error": "No se pudo consultar el gasto en OpenRouter.",
        }

    _USAGE_CACHE["at"] = now
    _USAGE_CACHE["data"] = result
    return result


def _build_document_fallback(
    doc_type: str,
    offer_title: str,
    company: str,
    detected_skills: list[str],
    missing_skills: list[str] | None = None,
) -> str:
    skills_txt = ", ".join(detected_skills[:5]) if detected_skills else "desarrollo de software"
    missing_txt = ", ".join((missing_skills or [])[:4])
    company_txt = f" en {company}" if company else ""
    if doc_type == "summary":
        return (
            f"Perfil orientado a {offer_title or 'el puesto'}, con experiencia en {skills_txt}. "
            "Enfocado en entregar soluciones practicas, codigo mantenible y mejora continua."
        )
    if doc_type == "interview_prep":
        questions = [
            f"1. Cuentanos un proyecto reciente donde hayas aplicado {skills_txt}. Que reto tecnico resolviste?",
            f"2. Por que te interesa el puesto de {offer_title or 'esta oferta'}{company_txt}?",
            "3. Como organizas tus pruebas y validas que un cambio no rompa funcionalidades existentes?",
            "4. Describe un fallo complejo en produccion o desarrollo y como lo diagnosticaste.",
            "5. Como priorizas tareas cuando coinciden entregas urgentes con deuda tecnica?",
        ]
        if missing_txt:
            questions.append(
                f"6. La oferta menciona {missing_txt}: cual es tu experiencia actual o como te pondrias al dia rapido?"
            )
        return "\n\n".join(questions)
    return (
        f"Hola,\n\nPresento mi candidatura al puesto de {offer_title or 'la oferta'}{company_txt}. "
        f"Aporto experiencia en {skills_txt} y ganas de contribuir desde el primer dia a los objetivos del equipo.\n\n"
        "Quedo a vuestra disposicion para ampliar cualquier detalle en una entrevista.\n\nUn saludo."
    )


def generate_career_document(
    doc_type: str,
    cv_text: str,
    offer_text: str,
    offer_title: str = "",
    company: str = "",
    detected_skills: list[str] | None = None,
    missing_skills: list[str] | None = None,
) -> tuple[str, str]:
    """Genera resumen profesional, carta o preguntas de entrevista con OpenRouter o respaldo local."""
    api_key, base_url, model, effort, provider_sort = get_openrouter_config()
    if api_key:
        company_txt = f" en {company}" if company else ""
        if doc_type == "summary":
            instruction = (
                "Redacta en espanol un resumen profesional para CV (maximo 4 lineas, tono profesional y directo, "
                "sin titulo ni markdown) adaptado a esta oferta."
            )
            max_tokens = 250
        elif doc_type == "interview_prep":
            missing_txt = ", ".join(missing_skills or []) or "ninguna detectada"
            instruction = (
                f"Actua como entrevistador tecnico para el puesto '{offer_title or 'la oferta'}'{company_txt}. "
                "Escribe en espanol exactamente 6 preguntas probables de entrevista (tecnicas y de comportamiento) "
                "numeradas del 1 al 6, centradas en los requisitos de la oferta y en estos huecos del CV: "
                f"{missing_txt}. Tras cada pregunta anade una pista breve de 1 linea sobre como responderla. Sin markdown."
            )
            max_tokens = 650
        else:
            instruction = (
                f"Redacta en espanol una carta de presentacion breve y personalizada para el puesto "
                f"'{offer_title or 'la oferta'}'{company_txt} (3 parrafos cortos, sin markdown ni marcadores entre corchetes)."
            )
            max_tokens = 500

        prompt = (
            f"{instruction}\n\n"
            f"CV (extracto): {cv_text[:2000]}\n\n"
            f"Oferta: {offer_text[:2000]}"
        )
        payload: dict = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
            "max_tokens": max_tokens,
        }
        if effort:
            payload["reasoning"] = {"effort": effort}
        if provider_sort:
            payload["provider"] = {"sort": provider_sort}

        try:
            response = httpx.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=30.0,
            )
            if response.status_code == 200:
                content = response.json()["choices"][0]["message"]["content"].strip()
                if content:
                    return content, "openrouter"
        except Exception:
            pass

    return (
        _build_document_fallback(
            doc_type,
            offer_title,
            company,
            detected_skills or [],
            missing_skills or [],
        ),
        "template",
    )


def generate_ai_recommendations(
    cv_text: str,
    offer_text: str,
    match_percentage: int,
    detected_skills: list[str],
    missing_skills: list[str],
) -> tuple[list[str] | None, str | None]:
    """Prioridad: OpenRouter (patron Toreto) -> LLM local -> None (reglas locales)."""
    or_tips = generate_openrouter_recommendations(
        cv_text, offer_text, match_percentage, detected_skills, missing_skills
    )
    if or_tips:
        return or_tips, "openrouter"

    local_tips = generate_local_recommendations(
        cv_text, offer_text, match_percentage, detected_skills, missing_skills
    )
    if local_tips:
        return local_tips, "local_llm"

    return None, None

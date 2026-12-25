import os
from urllib.parse import urlparse
import httpx

DEFAULT_LOCAL_URLS = (
    "http://127.0.0.1:1234/v1",   # LM Studio local
    "http://127.0.0.1:11434/v1",  # Ollama local
)

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _is_local_url(url: str) -> bool:
    """Restringe las llamadas a servidores locales para evitar APIs externas de pago."""
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and (parsed.hostname or "").lower() in LOCAL_HOSTS


def get_local_llm_config() -> tuple[str | None, str | None]:
    """Lee LOCAL_LLM_URL y LOCAL_LLM_MODEL del entorno si apuntan a un host local."""
    raw_url = os.getenv("LOCAL_LLM_URL", "").strip().rstrip("/")
    model = os.getenv("LOCAL_LLM_MODEL", "").strip() or None

    if raw_url and _is_local_url(raw_url):
        return raw_url, model

    return None, model


def check_local_llm_status() -> dict:
    """Comprueba si hay un servidor LLM local (LM Studio u Ollama) disponible."""
    configured_url, configured_model = get_local_llm_config()
    candidates = [configured_url] if configured_url else list(DEFAULT_LOCAL_URLS)

    for base_url in candidates:
        if not base_url or not _is_local_url(base_url):
            continue
        try:
            response = httpx.get(f"{base_url}/models", timeout=1.5)
            if response.status_code == 200:
                payload = response.json()
                models = [m.get("id") for m in payload.get("data", []) if isinstance(m, dict) and m.get("id")]
                return {
                    "available": True,
                    "url": base_url,
                    "model": configured_model or (models[0] if models else None),
                    "models": models,
                }
        except Exception:
            continue

    return {
        "available": False,
        "url": configured_url,
        "model": configured_model,
        "models": [],
    }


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
    if not status["available"]:
        return None

    selected_model = model or status.get("model")
    if not selected_model:
        return None

    prompt = (
        "Eres un orientador laboral. Responde en espanol con exactamente 3 o 4 "
        "recomendaciones breves y accionables (una por linea, sin numeracion ni markdown) "
        "para mejorar este CV frente a la oferta.\n\n"
        f"Compatibilidad estimada: {match_percentage}%\n"
        f"Habilidades coincidentes: {', '.join(detected_skills) or 'ninguna'}\n"
        f"Habilidades faltantes: {', '.join(missing_skills) or 'ninguna'}\n\n"
        f"CV (extracto): {cv_text[:1800]}\n\n"
        f"Oferta (extracto): {offer_text[:1800]}"
    )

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
        lines = [line.strip(" -•*\t") for line in content.splitlines()]
        tips = [line for line in lines if len(line) >= 12]
        return tips[:5] or None
    except Exception:
        return None

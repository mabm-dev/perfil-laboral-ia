from io import BytesIO
import re
import unicodedata
from pypdf import PdfReader


# Catalogo curado de habilidades (100% local, sin APIs externas ni coste).
# Cada entrada mapea un nombre canonico a sus alias de busqueda en minusculas.
SKILL_CATALOG: dict[str, list[str]] = {
    "PHP": ["php"],
    "Laravel": ["laravel"],
    "Symfony": ["symfony"],
    "Python": ["python"],
    "FastAPI": ["fastapi", "fast api"],
    "Django": ["django"],
    "Flask": ["flask"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript", "ts"],
    "React": ["react", "reactjs", "react.js"],
    "Vue": ["vue", "vuejs", "vue.js"],
    "Angular": ["angular"],
    "Node.js": ["node.js", "nodejs", "node"],
    "Express": ["express", "expressjs", "express.js"],
    "Next.js": ["next.js", "nextjs"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    "Bootstrap": ["bootstrap"],
    "Java": ["java"],
    "Spring Boot": ["spring boot", "springboot"],
    "C#": ["c#", "csharp"],
    ".NET": [".net", "dotnet", "asp.net"],
    "C++": ["c++"],
    "Go": ["golang"],
    "Rust": ["rust"],
    "SQL": ["sql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "MariaDB": ["mariadb"],
    "SQLite": ["sqlite"],
    "MongoDB": ["mongodb", "mongo"],
    "Redis": ["redis"],
    "Docker": ["docker", "docker compose", "docker-compose"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Git": ["git"],
    "GitHub": ["github"],
    "GitLab": ["gitlab"],
    "CI/CD": ["ci/cd", "cicd", "github actions", "gitlab ci", "jenkins"],
    "Linux": ["linux", "ubuntu", "bash"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"],
    "GCP": ["gcp", "google cloud"],
    "API REST": ["api rest", "rest api", "restful", "rest"],
    "GraphQL": ["graphql"],
    "WebSockets": ["websocket", "websockets", "socket.io"],
    "Microservicios": ["microservicio", "microservicios", "microservice", "microservices"],
    "Testing": ["testing", "pruebas unitarias", "phpunit", "pytest", "jest", "vitest", "cypress", "playwright"],
    "Scrum / Agile": ["scrum", "agile", "agil", "kanban"],
    "WordPress": ["wordpress"],
    "Inglés": ["ingles", "english"],
}

STOPWORDS = {
    "para", "como", "con", "por", "los", "las", "del", "una", "uno", "unos", "unas",
    "que", "esta", "este", "estos", "estas", "sobre", "entre", "desde", "hasta",
    "pero", "mas", "menos", "muy", "bien", "todo", "todos", "toda", "todas",
    "sin", "ser", "estar", "tener", "hacer", "poder", "debe", "deben", "buscamos",
    "equipo", "trabajo", "puesto", "oferta", "empresa", "experiencia", "anos",
    "conocimiento", "conocimientos", "valoramos", "valorable", "requisitos", "funciones",
    "with", "from", "that", "this", "your", "will", "have", "team", "work", "role",
    "years", "experience", "skills", "required", "plus", "ability", "strong",
}


def normalize_text(text: str) -> str:
    """Pasa a minusculas y elimina tildes para comparar de forma consistente."""
    lowered = text.lower()
    decomposed = unicodedata.normalize("NFKD", lowered)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extrae el texto legible de un PDF usando pypdf."""
    reader = PdfReader(BytesIO(pdf_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages)
    return re.sub(r"\s+", " ", text).strip()


def _contains_alias(normalized_text: str, alias: str) -> bool:
    escaped = re.escape(alias)
    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return re.search(pattern, normalized_text) is not None


def detect_skills(text: str) -> list[str]:
    """Detecta habilidades del catalogo presentes en un texto."""
    normalized = normalize_text(text)
    found: list[str] = []

    for skill, aliases in SKILL_CATALOG.items():
        if any(_contains_alias(normalized, alias) for alias in aliases):
            found.append(skill)

    return found


def _extract_keywords(text: str) -> set[str]:
    normalized = normalize_text(text)
    tokens = re.findall(r"[a-z]{4,}", normalized)
    return {tok for tok in tokens if tok not in STOPWORDS}


def _build_recommendations(
    cv_text: str,
    match_percentage: int,
    detected_skills: list[str],
    missing_skills: list[str],
) -> list[str]:
    tips: list[str] = []

    if len(cv_text.strip()) < 80:
        tips.append(
            "El texto extraido del PDF es muy corto. Asegurate de que el CV no sea una imagen escaneada para que sea legible por sistemas ATS."
        )

    if missing_skills:
        top_missing = ", ".join(missing_skills[:5])
        tips.append(
            f"Si tienes experiencia con {top_missing}, mencionalo de forma explicita en tu CV y en tus proyectos."
        )
        if len(missing_skills) > 5:
            tips.append(
                "Prioriza las 3-5 tecnologias mas importantes que pide la oferta en tu resumen profesional."
            )

    if detected_skills:
        tips.append(
            "Refuerza tus habilidades coincidentes con resultados concretos (por ejemplo, proyectos, metricas o funcionalidades entregadas)."
        )

    if match_percentage >= 80:
        tips.append(
            "Tu perfil encaja muy bien con la oferta. Adapta el titulo y el primer parrafo del CV para destacar los requisitos clave."
        )
    elif match_percentage >= 50:
        tips.append(
            "Tienes una base solida para esta candidatura. Ajustar las palabras clave y detallar experiencia practica puede subir mucho tu compatibilidad."
        )
    else:
        tips.append(
            "La coincidencia actual es baja. Revisa si tu CV usa otros nombres para las mismas tecnologias o si conviene preparar una version orientada a este puesto."
        )

    return tips


def analyze_cv_against_offer(cv_text: str, offer_text: str) -> dict:
    """Compara el texto de un CV con una oferta y devuelve compatibilidad y recomendaciones."""
    cv_skills = detect_skills(cv_text)
    offer_skills = detect_skills(offer_text)

    if offer_skills:
        cv_set = set(cv_skills)
        detected_skills = [skill for skill in offer_skills if skill in cv_set]
        missing_skills = [skill for skill in offer_skills if skill not in cv_set]
        match_percentage = round((len(detected_skills) / len(offer_skills)) * 100)
    else:
        # Respaldo local si la oferta no usa tecnologias del catalogo.
        cv_keywords = _extract_keywords(cv_text)
        offer_keywords = _extract_keywords(offer_text)
        if offer_keywords:
            shared = sorted(offer_keywords & cv_keywords)
            missing_kw = sorted(offer_keywords - cv_keywords)
            detected_skills = cv_skills or shared[:10]
            missing_skills = missing_kw[:10]
            match_percentage = min(100, round((len(shared) / len(offer_keywords)) * 100))
        else:
            detected_skills = cv_skills
            missing_skills = []
            match_percentage = 0

    recommendations = _build_recommendations(
        cv_text=cv_text,
        match_percentage=match_percentage,
        detected_skills=detected_skills,
        missing_skills=missing_skills,
    )

    return {
        "match_percentage": match_percentage,
        "detected_skills": detected_skills,
        "missing_skills": missing_skills,
        "recommendations": recommendations,
        "cv_skills": cv_skills,
        "offer_skills": offer_skills,
    }

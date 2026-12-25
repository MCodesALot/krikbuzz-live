import json
import logging
from threading import Lock

from app.services.llm_service import (
    generate_text,
    LLMServiceError,
)

logger = logging.getLogger(__name__)

# Safe fallback phrases for every supported delivery outcome.
FALLBACK_PHRASES = {
    "dot": "No run",
    "single": "One run",
    "double": "Two runs",
    "triple": "Three runs",
    "four": "Four runs",
    "six": "Six runs",
    "wicket": "Wicket",
    "wide": "Wide ball",
    "no_ball": "No-ball",
}

# Restrict AI-generated phrases to known, factual descriptions.
ALLOWED_PHRASES = {
    "dot": ["No run", "Dot ball", "No runs scored"],
    "single": ["One run", "A single", "Single taken"],
    "double": ["Two runs", "A double", "Two runs added"],
    "triple": ["Three runs", "Three runs added"],
    "four": ["Four runs", "Four runs added"],
    "six": ["Six runs", "Six runs added"],
    "wicket": ["Wicket", "A wicket falls", "Wicket lost"],
    "wide": ["Wide ball", "Wide called", "A wide"],
    "no_ball": ["No-ball", "No-ball called", "A no-ball"],
}

COMMENTARY_INSTRUCTION = """
You are a cricket commentary editor.

You will receive a JSON object containing delivery
categories and permitted factual commentary phrases.

For each category, select and order the permitted
phrases from most engaging to least engaging.

Return a JSON object with the same categories.
Each category must contain a list of permitted phrases.

Do not introduce new phrases, player names, scores,
shot descriptions or unsupported match information.

Return only valid JSON without Markdown formatting.
"""

_phrase_cache: dict[str, list[str]] = {}
_cache_lock = Lock()


def initialize_commentary_templates() -> bool:
    """
    Use Gemini to select and order safe commentary phrases.

    Returns True when AI initialization succeeds.
    Falls back to deterministic commentary on failure.
    """

    try:
        response = generate_text(
            prompt=json.dumps(ALLOWED_PHRASES),
            system_instruction=COMMENTARY_INSTRUCTION,
            max_output_tokens=1024,
            temperature=0.2,
        )

        cleaned = response.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json")
            cleaned = cleaned.removeprefix("```")
            cleaned = cleaned.removesuffix("```").strip()

        parsed = json.loads(cleaned)

        if not isinstance(parsed, dict):
            raise ValueError("Invalid commentary response")

        validated = {}

        for category, allowed in ALLOWED_PHRASES.items():
            phrases = parsed.get(category)

            if not isinstance(phrases, list) or not phrases:
                raise ValueError(
                    f"Missing commentary category: {category}"
                )

            if any(
                not isinstance(phrase, str)
                or phrase not in allowed
                for phrase in phrases
            ):
                raise ValueError(
                    f"Unsupported phrase in {category}"
                )

            validated[category] = list(dict.fromkeys(phrases))

        with _cache_lock:
            _phrase_cache.clear()
            _phrase_cache.update(validated)

        logger.info("AI commentary phrases initialized")
        return True

    except (LLMServiceError, ValueError, TypeError):
        logger.warning(
            "AI commentary initialization failed; "
            "using deterministic fallback"
        )
        return False


def get_delivery_category(ball) -> str:
    """Determine the category from authoritative ball data."""

    if ball.extra_type == "wide":
        return "wide"

    if ball.extra_type == "no_ball":
        return "no_ball"

    if ball.is_wicket:
        return "wicket"

    categories = {
        0: "dot",
        1: "single",
        2: "double",
        3: "triple",
        4: "four",
        6: "six",
    }

    if ball.runs not in categories:
        raise ValueError("Unsupported delivery outcome")

    return categories[ball.runs]


def generate_commentary(ball) -> str:
    """
    Render commentary without making a live API request.

    All match statistics come directly from the ball record.
    """

    category = get_delivery_category(ball)

    with _cache_lock:
        phrases = _phrase_cache.get(category)

        if phrases:
            phrase = phrases[(ball.seq - 1) % len(phrases)]
        else:
            phrase = FALLBACK_PHRASES[category]

    delivery = f"{ball.over - 1}.{ball.ball_number}"

    score = f"{ball.total_runs}/{ball.total_wickets}"

    return (
        f"{delivery}: {phrase} — "
        f"{ball.batting_team} are {score}."
    )


def commentary_ai_ready() -> bool:
    """Return whether AI-selected phrases are available."""

    with _cache_lock:
        return bool(_phrase_cache)
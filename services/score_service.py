"""
MoodScore — Score personalizado de 0 a 100.

Factores:
  - Rating RAWG       (40%): calidad del juego según la comunidad
  - Viewers Twitch    (30%): tendencia actual del juego
  - Coincidencia mood (30%): qué tan bien encaja el género con el mood
"""

MOOD_GENEROS = {
    "relajado":     ["indie", "puzzle", "casual", "platformer"],
    "competitivo":  ["shooter", "fighting", "sports", "racing"],
    "estrategico":  ["strategy", "turn-based-strategy", "real-time-strategy", "simulation"],
    "aventurero":   ["adventure", "action-adventure", "rpg", "open-world"],
    "pocodetodo":   ["action", "adventure", "strategy", "rpg", "shooter"]
}

MAX_VIEWERS_REFERENCIA = 100_000  # viewers de referencia para normalizar Twitch


def calcular_mood_score(juego: dict, viewers_twitch: int, mood: str) -> float:
    """
    Calcula el MoodScore de un juego para un mood dado.

    Args:
        juego: dict con campos de RAWG (rating, genres, etc.)
        viewers_twitch: número de viewers actuales en Twitch
        mood: string del mood elegido por el usuario

    Returns:
        Float entre 0 y 100
    """
    # 1. Score de rating RAWG (máx 5.0 → normalizar a 0-100)
    rating_rawg = juego.get("rating", 0) or 0
    score_rating = min((rating_rawg / 5.0) * 100, 100)

    # 2. Score de Twitch (viewers normalizados)
    score_twitch = min((viewers_twitch / MAX_VIEWERS_REFERENCIA) * 100, 100)

    # 3. Score de coincidencia de mood con géneros del juego
    generos_objetivo = MOOD_GENEROS.get(mood, [])
    generos_juego = [g.get("slug", "").lower() for g in juego.get("genres", [])]

    coincidencias = sum(1 for g in generos_juego if g in generos_objetivo)
    max_posible = max(len(generos_objetivo), 1)
    score_mood = min((coincidencias / max_posible) * 100, 100)

    # Ponderación final
    mood_score = (score_rating * 0.40) + (score_twitch * 0.30) + (score_mood * 0.30)
    return round(mood_score, 1)


def desglose_score(juego: dict, viewers_twitch: int, mood: str) -> dict:
    """Retorna el desglose del score para mostrar al usuario."""
    rating_rawg = juego.get("rating", 0) or 0
    score_rating = min((rating_rawg / 5.0) * 100, 100)
    score_twitch = min((viewers_twitch / MAX_VIEWERS_REFERENCIA) * 100, 100)

    generos_objetivo = MOOD_GENEROS.get(mood, [])
    generos_juego = [g.get("slug", "").lower() for g in juego.get("genres", [])]
    coincidencias = sum(1 for g in generos_juego if g in generos_objetivo)
    max_posible = max(len(generos_objetivo), 1)
    score_mood = min((coincidencias / max_posible) * 100, 100)

    return {
        "rating_rawg": round(score_rating, 1),
        "tendencia_twitch": round(score_twitch, 1),
        "coincidencia_mood": round(score_mood, 1),
        "total": round((score_rating * 0.40) + (score_twitch * 0.30) + (score_mood * 0.30), 1)
    }

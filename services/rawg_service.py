import os
import random
import requests
from dotenv import load_dotenv

load_dotenv()

RAWG_API_KEY = os.getenv("RAWG_API_KEY")

# Mapa de slug de tienda RAWG -> URL base + nombre para mostrar
STORE_INFO = {
    "steam":            {"name": "Steam",           "url": "https://store.steampowered.com/search/?term={q}", "color": "#1b2838"},
    "epic-games":       {"name": "Epic Games",       "url": "https://store.epicgames.com/en-US/browse?q={q}",  "color": "#2f2f2f"},
    "gog":              {"name": "GOG",              "url": "https://www.gog.com/games?search={q}",           "color": "#86328a"},
    "xbox360":          {"name": "Xbox",             "url": "https://www.xbox.com/es-MX/Search?q={q}",        "color": "#107c10"},
    "xbox-store":       {"name": "Xbox",             "url": "https://www.xbox.com/es-MX/Search?q={q}",        "color": "#107c10"},
    "playstation-store":{"name": "PlayStation",      "url": "https://store.playstation.com/es-mx/search/{q}", "color": "#003791"},
    "nintendo":         {"name": "Nintendo eShop",   "url": "https://www.nintendo.com/search/#q={q}",         "color": "#e60012"},
    "itch":             {"name": "itch.io",          "url": "https://itch.io/search?q={q}",                   "color": "#fa5c5c"},
    "google-play":      {"name": "Google Play",      "url": "https://play.google.com/store/search?q={q}",     "color": "#34a853"},
    "apple-appstore":   {"name": "App Store",        "url": "https://apps.apple.com/search?term={q}",         "color": "#007aff"},
}

# Mapeo de plataformas a IDs de RAWG
PLATAFORMA_IDS = {
    "pc": 4,
    "playstation": 187,   # PS5 (incluye PS4 con id 18)
    "xbox": 186,          # Xbox Series X
    "nintendo": 7         # Nintendo Switch
}

# Mapeo de mood a géneros RAWG
MOOD_GENEROS = {
    "relajado":    "indie",
    "competitivo": "action",
    "estrategico": "strategy",
    "aventurero":  "adventure",
    "pocodetodo":  "action,adventure,strategy"
}

# Filtro de tiempo disponible a horas de juego aproximadas
TIEMPO_PLAYTIME = {
    "menos1h":  (0, 2),
    "1a3h":     (3, 10),
    "todo":     (10, 999)
}

# Juegos mock para desarrollo sin API
MOCK_JUEGOS = [
    {
        "name": "Hollow Knight",
        "rating": 4.5,
        "background_image": "https://media.rawg.io/media/games/4cf/4cfc6b7f1850590a4634b08bfab308ab.jpg",
        "genres": [{"slug": "indie"}, {"slug": "platformer"}],
        "playtime": 25,
        "stores": [{"store": {"slug": "steam"}}, {"store": {"slug": "gog"}}]
    },
    {
        "name": "Celeste",
        "rating": 4.7,
        "background_image": "https://media.rawg.io/media/games/594/59487800889ebfd600773b0c8e0e1593.jpg",
        "genres": [{"slug": "indie"}, {"slug": "platformer"}],
        "playtime": 8,
        "stores": [{"store": {"slug": "steam"}}, {"store": {"slug": "epic-games"}}, {"store": {"slug": "nintendo"}}]
    },
    {
        "name": "Stardew Valley",
        "rating": 4.6,
        "background_image": "https://media.rawg.io/media/games/713/713269608dc8f2f40f5a670a14b2de94.jpg",
        "genres": [{"slug": "indie"}, {"slug": "casual"}],
        "playtime": 80,
        "stores": [{"store": {"slug": "steam"}}, {"store": {"slug": "gog"}}, {"store": {"slug": "nintendo"}}]
    }
]


def obtener_juegos_por_modo(modo, plataforma, tiempo_disponible="todo", cantidad=5, excluir=None, tags_extra=None):
    """
    Obtiene juegos de RAWG filtrados por mood, plataforma y tiempo.
    Randomiza la página y el ordenamiento para mayor variedad.
    Acepta lista `excluir` con nombres de juegos a omitir (historial).
    Acepta `tags_extra` como lista de tags RAWG adicionales (e.g. ['free-to-play', 'multiplayer']).
    """
    if os.getenv("MOCK_MODE") == "true" or not RAWG_API_KEY:
        return MOCK_JUEGOS[:cantidad]

    genero = MOOD_GENEROS.get(modo, "action")
    platform_id = PLATAFORMA_IDS.get(plataforma, 4)
    rango_tiempo = TIEMPO_PLAYTIME.get(tiempo_disponible, (0, 999))
    excluir_set = {n.lower() for n in (excluir or [])}

    # Rotar ordenamiento para variar resultados
    ordering = random.choice(["-rating", "-metacritic", "-added", "-rating"])

    # Página aleatoria: 1-4 para distintos resultados en cada búsqueda
    page = random.randint(1, 4)

    url = "https://api.rawg.io/api/games"
    params = {
        "key":        RAWG_API_KEY,
        "genres":     genero,
        "platforms":  platform_id,
        "page_size":  cantidad * 6,
        "ordering":   ordering,
        "metacritic": "60,100",
        "page":       page,
    }
    if tags_extra:
        params["tags"] = ",".join(tags_extra)

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.Timeout:
        print("[RAWG] Timeout al conectar con la API.")
        return None
    except requests.exceptions.RequestException as e:
        print(f"[RAWG] Error de conexión: {e}")
        return None

    juegos = data.get("results", [])

    # Si la página aleatoria vino vacía, reintentar con página 1
    if not juegos:
        params["page"] = 1
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            juegos = response.json().get("results", [])
        except Exception:
            return None

    # Excluir juegos ya vistos por el usuario
    if excluir_set:
        juegos = [j for j in juegos if j.get("name", "").lower() not in excluir_set]

    # Filtrar por tiempo de juego estimado
    min_h, max_h = rango_tiempo
    filtrados = [
        j for j in juegos
        if min_h <= (j.get("playtime") or 0) <= max_h
    ]

    # Si el filtro dejó pocos, usar el pool sin filtrar
    if len(filtrados) < 2:
        filtrados = juegos

    # Mezclar para no devolver siempre en el mismo orden dentro de la página
    random.shuffle(filtrados)

    return filtrados[:cantidad] if filtrados else None

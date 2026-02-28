import os
import requests
from dotenv import load_dotenv

load_dotenv()

TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")

# Importamos el helper de token del servicio principal para no duplicar lógica
from services.twitch_service import _obtener_token

# Juegos mock para desarrollo
MOCK_TRENDING = [
    {"id": "1", "name": "League of Legends", "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/21779-285x380.jpg", "viewer_count": 280000, "twitch_url": "https://www.twitch.tv/directory/game/League%20of%20Legends"},
    {"id": "2", "name": "Fortnite",           "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/33214-285x380.jpg", "viewer_count": 195000, "twitch_url": "https://www.twitch.tv/directory/game/Fortnite"},
    {"id": "3", "name": "Minecraft",          "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/27471-285x380.jpg", "viewer_count": 140000, "twitch_url": "https://www.twitch.tv/directory/game/Minecraft"},
    {"id": "4", "name": "Valorant",           "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/516575-285x380.jpg", "viewer_count": 130000, "twitch_url": "https://www.twitch.tv/directory/game/Valorant"},
    {"id": "5", "name": "Counter-Strike 2",   "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/32399-285x380.jpg", "viewer_count": 120000, "twitch_url": "https://www.twitch.tv/directory/game/Counter-Strike%202"},
    {"id": "6", "name": "GTA V",              "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/32982-285x380.jpg", "viewer_count": 115000, "twitch_url": "https://www.twitch.tv/directory/game/Grand%20Theft%20Auto%20V"},
    {"id": "7", "name": "Dota 2",             "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/29595-285x380.jpg", "viewer_count": 90000,  "twitch_url": "https://www.twitch.tv/directory/game/Dota%202"},
    {"id": "8", "name": "Apex Legends",       "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/511224-285x380.jpg", "viewer_count": 80000,  "twitch_url": "https://www.twitch.tv/directory/game/Apex%20Legends"},
    {"id": "9", "name": "Overwatch 2",        "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/515025-285x380.jpg", "viewer_count": 70000,  "twitch_url": "https://www.twitch.tv/directory/game/Overwatch%202"},
    {"id": "10","name": "Elden Ring",          "box_art_url": "https://static-cdn.jtvnw.net/ttv-boxart/1659736655-285x380.jpg", "viewer_count": 55000, "twitch_url": "https://www.twitch.tv/directory/game/Elden%20Ring"},
]


def obtener_top_juegos_twitch(cantidad=15):
    """
    Retorna los juegos más vistos ahora mismo en Twitch.
    Cada item: {id, name, box_art_url, viewer_count, twitch_url}
    """
    if os.getenv("MOCK_MODE") == "true" or not TWITCH_CLIENT_ID or not TWITCH_CLIENT_SECRET:
        return MOCK_TRENDING[:cantidad]

    token = _obtener_token()
    if not token:
        return MOCK_TRENDING[:cantidad]

    headers = {
        "Client-ID": TWITCH_CLIENT_ID,
        "Authorization": f"Bearer {token}"
    }

    try:
        resp = requests.get(
            "https://api.twitch.tv/helix/games/top",
            headers=headers,
            params={"first": cantidad},
            timeout=8
        )
        resp.raise_for_status()
        games = resp.json().get("data", [])
    except requests.exceptions.RequestException as e:
        print(f"[TwitchTrending] Error: {e}")
        return MOCK_TRENDING[:cantidad]

    if not games:
        return MOCK_TRENDING[:cantidad]

    # Para cada juego, obtener el total de viewers de sus streams activos
    resultado = []
    for game in games:
        game_id   = game["id"]
        game_name = game["name"]
        # box_art_url viene como template, reemplazar {width}x{height}
        box_art = game.get("box_art_url", "").replace("{width}", "285").replace("{height}", "380")
        twitch_url = f"https://www.twitch.tv/directory/game/{requests.utils.quote(game_name)}"

        # Obtener viewers sumando streams top del juego
        try:
            s_resp = requests.get(
                "https://api.twitch.tv/helix/streams",
                headers=headers,
                params={"game_id": game_id, "first": 20},
                timeout=6
            )
            s_resp.raise_for_status()
            streams = s_resp.json().get("data", [])
            viewer_count = sum(s["viewer_count"] for s in streams)
        except Exception:
            viewer_count = 0

        resultado.append({
            "id":           game_id,
            "name":         game_name,
            "box_art_url":  box_art,
            "viewer_count": viewer_count,
            "twitch_url":   twitch_url,
        })

    # Ordenar por viewers descendente
    resultado.sort(key=lambda x: x["viewer_count"], reverse=True)
    return resultado

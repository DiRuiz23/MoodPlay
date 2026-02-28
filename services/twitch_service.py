import os
import requests
from dotenv import load_dotenv

load_dotenv()

TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")

_twitch_token = None

def _obtener_token():
    """Obtiene o reutiliza el token de acceso de Twitch."""
    global _twitch_token
    if _twitch_token:
        return _twitch_token
    try:
        response = requests.post(
            "https://id.twitch.tv/oauth2/token",
            params={
                "client_id": TWITCH_CLIENT_ID,
                "client_secret": TWITCH_CLIENT_SECRET,
                "grant_type": "client_credentials"
            },
            timeout=8
        )
        response.raise_for_status()
        _twitch_token = response.json().get("access_token")
        return _twitch_token
    except requests.exceptions.RequestException as e:
        print(f"[Twitch] Error al obtener token: {e}")
        return None

def obtener_viewers(nombre_juego):
    """Retorna el número de viewers actuales del juego en Twitch."""
    if not TWITCH_CLIENT_ID or not TWITCH_CLIENT_SECRET or os.getenv("MOCK_MODE") == "true":
        # Mock: viewers aleatorios simulados
        import random
        return random.randint(500, 80000)

    token = _obtener_token()
    if not token:
        return 0

    try:
        # Primero buscar el ID del juego en Twitch
        headers = {
            "Client-ID": TWITCH_CLIENT_ID,
            "Authorization": f"Bearer {token}"
        }
        game_resp = requests.get(
            "https://api.twitch.tv/helix/games",
            headers=headers,
            params={"name": nombre_juego},
            timeout=8
        )
        game_resp.raise_for_status()
        game_data = game_resp.json()

        if not game_data.get("data"):
            return 0

        game_id = game_data["data"][0]["id"]

        # Luego obtener los streams activos del juego
        streams_resp = requests.get(
            "https://api.twitch.tv/helix/streams",
            headers=headers,
            params={"game_id": game_id, "first": 20},
            timeout=8
        )
        streams_resp.raise_for_status()
        streams_data = streams_resp.json()

        total_viewers = sum(s["viewer_count"] for s in streams_data.get("data", []))
        return total_viewers

    except requests.exceptions.RequestException as e:
        print(f"[Twitch] Error al obtener viewers de '{nombre_juego}': {e}")
        return 0

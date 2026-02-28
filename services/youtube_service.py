import os
import requests
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

MOCK_TRAILERS = {
    "default": "https://www.youtube.com/embed/dQw4w9WgXcQ"
}

def buscar_trailer(nombre_juego):
    """Busca el trailer oficial de un juego en YouTube. Retorna URL embebible."""
    if not YOUTUBE_API_KEY or os.getenv("MOCK_MODE") == "true":
        return MOCK_TRAILERS.get("default")

    try:
        url = "https://www.googleapis.com/youtube/v3/search"
        params = {
            "key": YOUTUBE_API_KEY,
            "q": f"{nombre_juego} official trailer",
            "part": "snippet",
            "type": "video",
            "maxResults": 1,
            "videoEmbeddable": "true"
        }
        response = requests.get(url, params=params, timeout=8)
        response.raise_for_status()
        data = response.json()

        if data.get("items"):
            video_id = data["items"][0]["id"]["videoId"]
            return f"https://www.youtube.com/embed/{video_id}"

    except requests.exceptions.RequestException as e:
        print(f"[YouTube] Error al buscar trailer de '{nombre_juego}': {e}")

    return None

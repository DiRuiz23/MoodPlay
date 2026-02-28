import os
import requests
from dotenv import load_dotenv

load_dotenv()

RAWG_API_KEY = os.getenv("RAWG_API_KEY")
BASE_URL = "https://api.rawg.io/api"


def obtener_detalle_juego(slug):
    """
    Obtiene info detallada de un juego: descripción, géneros, tiendas,
    publishers, screenshots y juegos similares.
    """
    if not RAWG_API_KEY:
        return None

    try:
        detail_resp = requests.get(
            f"{BASE_URL}/games/{slug}",
            params={"key": RAWG_API_KEY},
            timeout=10
        )
        detail_resp.raise_for_status()
        detail = detail_resp.json()
    except requests.exceptions.RequestException as e:
        print(f"[RAWG detail] Error: {e}")
        return None

    # Screenshots
    try:
        ss_resp = requests.get(
            f"{BASE_URL}/games/{slug}/screenshots",
            params={"key": RAWG_API_KEY, "page_size": 8},
            timeout=8
        )
        ss_resp.raise_for_status()
        screenshots = [s["image"] for s in ss_resp.json().get("results", [])]
    except Exception:
        screenshots = []

    # Juegos similares (same genres, top rating)
    similares = []
    try:
        gen_slugs = ",".join(g["slug"] for g in detail.get("genres", [])[:2])
        if gen_slugs:
            sim_resp = requests.get(
                f"{BASE_URL}/games",
                params={
                    "key": RAWG_API_KEY,
                    "genres": gen_slugs,
                    "ordering": "-rating",
                    "page_size": 6,
                    "exclude_additions": True,
                    "metacritic": "70,100"
                },
                timeout=8
            )
            sim_resp.raise_for_status()
            for j in sim_resp.json().get("results", []):
                if j.get("slug") != slug:
                    similares.append({
                        "slug":  j.get("slug"),
                        "name":  j.get("name"),
                        "image": j.get("background_image"),
                        "rating": j.get("rating", 0)
                    })
            similares = similares[:5]
    except Exception:
        pass

    # Parsear tiendas usando STORE_INFO del rawg_service
    from services.rawg_service import STORE_INFO
    tiendas = []
    for s in detail.get("stores", []):
        slug_tienda = s.get("store", {}).get("slug", "")
        info = STORE_INFO.get(slug_tienda)
        if info:
            url = info["url"].replace("{q}", detail.get("name", "").replace(" ", "+"))
            tiendas.append({"name": info["name"], "url": url, "color": info["color"]})

    # Descripción limpia (eliminar etiquetas HTML básicas)
    import re
    descripcion_raw = detail.get("description") or detail.get("description_raw") or ""
    descripcion = re.sub(r"<[^>]+>", "", descripcion_raw)[:800]

    return {
        "slug":         detail.get("slug"),
        "nombre":       detail.get("name"),
        "rating":       detail.get("rating", 0),
        "metacritic":   detail.get("metacritic"),
        "imagen":       detail.get("background_image"),
        "descripcion":  descripcion,
        "playtime":     detail.get("playtime", 0),
        "generos":      [g["name"] for g in detail.get("genres", [])],
        "publishers":   [p["name"] for p in detail.get("publishers", [])[:3]],
        "released":     detail.get("released"),
        "website":      detail.get("website"),
        "screenshots":  screenshots,
        "similares":    similares,
        "tiendas":      tiendas,
    }

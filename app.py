from flask import Flask, render_template, request, jsonify, redirect, url_for
from config import Config
from models import db, RecommendationHistory
from services.rawg_service import obtener_juegos_por_modo, STORE_INFO
from services.rawg_detail_service import obtener_detalle_juego
from services.youtube_service import buscar_trailer
from services.twitch_service import obtener_viewers
from services.twitch_trending_service import obtener_top_juegos_twitch
from services.score_service import calcular_mood_score, desglose_score

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/recomendar", methods=["POST"])
def recomendar():
    modo = request.form.get("modo", "relajado")
    plataforma = request.form.get("plataforma", "pc")
    tiempo = request.form.get("tiempo", "todo")
    apodo = request.form.get("apodo", "Anónimo").strip() or "Anónimo"

    # Obtener juegos ya vistos por el usuario para excluirlos de las nuevas recomendaciones
    vistos = (
        RecommendationHistory.query
        .filter(
            RecommendationHistory.apodo == apodo,
            RecommendationHistory.nombre_juego.isnot(None)
        )
        .with_entities(RecommendationHistory.nombre_juego)
        .order_by(RecommendationHistory.id.desc())
        .limit(30)
        .all()
    )
    excluir = [v[0] for v in vistos if v[0]]

    # Feature 3: Filtros adicionales (F2P, multijugador)
    tags_extra = []
    if request.form.get("f2p") == "1":
        tags_extra.append("free-to-play")
    if request.form.get("multijugador") == "1":
        tags_extra.append("multiplayer")

    juegos_raw = obtener_juegos_por_modo(modo, plataforma, tiempo, cantidad=5,
                                         excluir=excluir,
                                         tags_extra=tags_extra if tags_extra else None)


    if not juegos_raw:
        return render_template("index.html", error="No encontramos juegos para ese mood. ¡Intenta otra combinación!")

    resultados = []
    for juego in juegos_raw:
        nombre = juego.get("name", "Desconocido")
        viewers = obtener_viewers(nombre)
        trailer_url = buscar_trailer(nombre)
        score = calcular_mood_score(juego, viewers, modo)
        desglose = desglose_score(juego, viewers, modo)

        entry = RecommendationHistory(
            apodo=apodo,
            modo=modo,
            plataforma=plataforma,
            tiempo_disponible=tiempo,
            nombre_juego=nombre,
            rating=juego.get("rating", 0),
            mood_score=score
        )
        db.session.add(entry)
        db.session.flush()  # para obtener el id antes del commit

        # Construir botones de tienda
        stores_raw = juego.get("stores", []) or []
        tiendas = []
        for s in stores_raw:
            store_slug = s.get("store", {}).get("slug", "")
            info = STORE_INFO.get(store_slug)
            if info:
                url = info["url"].replace("{q}", nombre.replace(" ", "+"))
                tiendas.append({"name": info["name"], "url": url, "color": info["color"]})

        resultados.append({
            "id": entry.id,
            "nombre": nombre,
            "slug": juego.get("slug", ""),
            "rating": juego.get("rating", 0),
            "imagen": juego.get("background_image", ""),
            "generos": [g["slug"] for g in juego.get("genres", [])],
            "playtime": juego.get("playtime", 0),
            "viewers_twitch": viewers,
            "trailer_url": trailer_url,
            "mood_score": score,
            "desglose": desglose,
            "tiendas": tiendas
        })

    db.session.commit()

    # Ordenar por MoodScore descendente
    resultados.sort(key=lambda x: x["mood_score"], reverse=True)

    return render_template("resultado.html",
                           resultados=resultados,
                           modo=modo,
                           plataforma=plataforma,
                           apodo=apodo)


@app.route("/favorito/<int:entry_id>", methods=["POST"])
def toggle_favorito(entry_id):
    entry = RecommendationHistory.query.get_or_404(entry_id)
    entry.es_favorito = not entry.es_favorito
    db.session.commit()
    return jsonify({"favorito": entry.es_favorito})


@app.route("/feedback/<int:entry_id>", methods=["POST"])
def feedback(entry_id):
    entry = RecommendationHistory.query.get_or_404(entry_id)
    valor = request.form.get("valor")  # 'like' o 'dislike'
    if valor in ("like", "dislike"):
        entry.feedback = valor
        db.session.commit()
    return jsonify({"feedback": entry.feedback})


@app.route("/historial")
def historial():
    apodo = request.args.get("apodo", "")
    query = RecommendationHistory.query.filter(
        RecommendationHistory.nombre_juego.isnot(None),
        RecommendationHistory.nombre_juego != ''
    ).order_by(RecommendationHistory.id.desc())
    if apodo:
        query = query.filter_by(apodo=apodo)
    entradas = query.limit(50).all()
    return render_template("historial.html", entradas=entradas, apodo=apodo)


@app.route("/top")
def top():
    # Top juegos más recomendados globalmente
    from sqlalchemy import func
    top_juegos = (
        db.session.query(
            RecommendationHistory.nombre_juego,
            func.count(RecommendationHistory.id).label("veces"),
            func.avg(RecommendationHistory.mood_score).label("score_promedio")
        )
        .group_by(RecommendationHistory.nombre_juego)
        .order_by(func.count(RecommendationHistory.id).desc())
        .limit(10)
        .all()
    )
    return render_template("historial.html", top_juegos=top_juegos, entradas=[], apodo="")

@app.route("/perfil/<apodo>")
def perfil(apodo):
    from sqlalchemy import func
    base = RecommendationHistory.query.filter(
        RecommendationHistory.apodo == apodo,
        RecommendationHistory.nombre_juego.isnot(None),
        RecommendationHistory.nombre_juego != ''
    )

    # Stats generales
    total = base.count()
    score_prom = db.session.query(
        func.avg(RecommendationHistory.mood_score)
    ).filter(
        RecommendationHistory.apodo == apodo,
        RecommendationHistory.mood_score.isnot(None)
    ).scalar() or 0

    # Mood favorito
    mood_stats = (
        db.session.query(
            RecommendationHistory.modo,
            func.count(RecommendationHistory.id).label("n")
        )
        .filter(RecommendationHistory.apodo == apodo)
        .group_by(RecommendationHistory.modo)
        .order_by(func.count(RecommendationHistory.id).desc())
        .all()
    )
    mood_favorito = mood_stats[0].modo if mood_stats else "—"
    mood_max = mood_stats[0].n if mood_stats else 1

    # Géneros más recomendados (top 5 juegos = aprox géneros via nombre)
    top_juegos = (
        db.session.query(
            RecommendationHistory.nombre_juego,
            func.count(RecommendationHistory.id).label("veces"),
            func.avg(RecommendationHistory.mood_score).label("score_prom")
        )
        .filter(
            RecommendationHistory.apodo == apodo,
            RecommendationHistory.nombre_juego.isnot(None),
            RecommendationHistory.nombre_juego != ''
        )
        .group_by(RecommendationHistory.nombre_juego)
        .order_by(func.count(RecommendationHistory.id).desc())
        .limit(5)
        .all()
    )

    # Favoritos marcados
    favoritos = base.filter(RecommendationHistory.es_favorito == True).order_by(
        RecommendationHistory.id.desc()
    ).limit(6).all()

    # Historial reciente
    recientes = base.order_by(RecommendationHistory.id.desc()).limit(8).all()

    # Plataforma más usada
    plat_stats = (
        db.session.query(
            RecommendationHistory.plataforma,
            func.count(RecommendationHistory.id).label("n")
        )
        .filter(RecommendationHistory.apodo == apodo)
        .group_by(RecommendationHistory.plataforma)
        .order_by(func.count(RecommendationHistory.id).desc())
        .first()
    )
    plataforma_fav = plat_stats.plataforma if plat_stats else "—"

    # Likes vs dislikes
    likes = base.filter(RecommendationHistory.feedback == "like").count()
    dislikes = base.filter(RecommendationHistory.feedback == "dislike").count()

    if total == 0:
        return render_template("perfil.html", apodo=apodo, existe=False)

    return render_template("perfil.html",
        apodo=apodo, existe=True,
        total=total,
        score_prom=round(score_prom, 1),
        mood_favorito=mood_favorito,
        mood_stats=mood_stats,
        mood_max=mood_max,
        top_juegos=top_juegos,
        favoritos=favoritos,
        recientes=recientes,
        plataforma_fav=plataforma_fav,
        likes=likes,
        dislikes=dislikes,
    )

@app.route("/juego/<slug>")
def detalle_juego(slug):
    juego = obtener_detalle_juego(slug)
    trailer_url = buscar_trailer(juego["nombre"]) if juego else None
    viewers_twitch = obtener_viewers(juego["nombre"]) if juego else 0
    return render_template("juego.html",
        juego=juego,
        trailer_url=trailer_url,
        viewers_twitch=viewers_twitch
    )

@app.route("/buscar")
def buscar():
    query = request.args.get("q", "").strip()
    resultados = []
    if query:
        import requests as req_lib
        from services.rawg_service import RAWG_API_KEY, STORE_INFO
        try:
            resp = req_lib.get(
                "https://api.rawg.io/api/games",
                params={"key": RAWG_API_KEY, "search": query, "page_size": 6},
                timeout=10
            )
            resp.raise_for_status()
            juegos = resp.json().get("results", [])
        except Exception:
            juegos = []

        for j in juegos:
            nombre = j.get("name", "")
            slug_j = j.get("slug", "")
            # Viewers Twitch
            try:
                viewers = obtener_viewers(nombre)
            except Exception:
                viewers = 0
            # Store links
            tiendas = []
            for s in (j.get("stores") or []):
                store_slug = s.get("store", {}).get("slug", "")
                info = STORE_INFO.get(store_slug)
                if info:
                    url = info["url"].replace("{q}", nombre.replace(" ", "+"))
                    tiendas.append({"name": info["name"], "url": url, "color": info["color"]})
            # Descripción: usamos description_raw si viene, sino vacío
            descripcion = (j.get("description_raw") or "")[:300]
            resultados.append({
                "nombre": nombre,
                "slug": slug_j,
                "rating": j.get("rating", 0),
                "imagen": j.get("background_image", ""),
                "generos": [g["name"] for g in j.get("genres", [])],
                "playtime": j.get("playtime", 0),
                "viewers_twitch": viewers,
                "tiendas": tiendas,
                "descripcion": descripcion,
            })
    return render_template("buscar.html", query=query, resultados=resultados)

@app.route("/trending")
def trending():
    juegos = obtener_top_juegos_twitch(cantidad=15)
    return render_template("trending.html", juegos=juegos)






if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class RecommendationHistory(db.Model):
    __tablename__ = "recommendation_history"

    id = db.Column(db.Integer, primary_key=True)
    apodo = db.Column(db.String(50), nullable=True)
    modo = db.Column(db.String(50), nullable=False)
    plataforma = db.Column(db.String(50), nullable=False)
    tiempo_disponible = db.Column(db.String(20), nullable=True)
    nombre_juego = db.Column(db.String(200), nullable=False)
    rating = db.Column(db.Float)
    mood_score = db.Column(db.Float)
    es_favorito = db.Column(db.Boolean, default=False)
    feedback = db.Column(db.String(10), nullable=True)  # 'like', 'dislike', o None
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)

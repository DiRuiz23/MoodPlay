import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')

    SQLALCHEMY_DATABASE_URI = (
        f"mssql+pyodbc://localhost/{os.getenv('DB_NAME')}"
        "?driver=ODBC+Driver+17+for+SQL+Server"
        "&Trusted_Connection=yes"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # API Keys externas
    RAWG_API_KEY = os.getenv('RAWG_API_KEY')
    YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY')
    TWITCH_CLIENT_ID = os.getenv('TWITCH_CLIENT_ID')
    TWITCH_CLIENT_SECRET = os.getenv('TWITCH_CLIENT_SECRET')

    # Modo mock para desarrollo sin APIs externas
    MOCK_MODE = os.getenv('MOCK_MODE', 'false')
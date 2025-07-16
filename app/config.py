class Config:
    SECRET_KEY = "Gokul"
    SQLALCHEMY_DATABASE_URI = "sqlite:///database.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_TYPE = "filesystem"

    CELERY_BROKER_URL = 'redis://127.0.0.1:6300/1'
    CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6300/1'
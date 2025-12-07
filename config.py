import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-key-2025'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///cyberclub.db'  # БЕЗ instance — просто в корень
    SQLALCHEMY_TRACK_MODIFICATIONS = False
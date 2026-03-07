"""
Конфигурация проекта. Загружает переменные из .env файла.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Groq AI
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# WebApp URL (GitHub Pages)
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://mrwebbed01-tech.github.io/chemistry-tma/")

# Database
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "alp.db")

# API
API_HOST = "0.0.0.0"
API_PORT = 8000

# Формула знаний (EMA weight)
KNOWLEDGE_WEIGHT = 0.3

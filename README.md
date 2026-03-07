# 🧪 Chemistry TMA — Умный урок по химии

Образовательное Telegram Mini App для 9 класса по химии.
ИИ адаптирует уроки под личные интересы и хобби ученика.

## 📁 Структура проекта

```
chemistry-tma/
├── bot/              → Telegram бот (Aiogram)
├── tma/              → Фронтенд Mini App (HTML/JS/Tailwind)
├── database/         → Работа с SQLite базой данных
├── ai_integration/   → Интеграция с Gemini API
├── content/          → Учебный контент (темы, вопросы)
├── .env              → Секретные ключи (НЕ коммитить в git!)
├── requirements.txt  → Зависимости Python
└── test_gemini.py    → Тест подключения к Gemini
```

## 🚀 Быстрый старт

```bash
# 1. Создай виртуальное окружение
python -m venv venv

# 2. Активируй его (Windows)
venv\Scripts\activate

# 3. Установи зависимости
pip install -r requirements.txt

# 4. Добавь ключи в .env файл

# 5. Проверь подключение к Gemini
python test_gemini.py
```

## 🧠 Пользовательский путь

```
Старт → Ввод хобби → Выбор темы → Генерация урока (ИИ) → Тест
```

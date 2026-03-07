"""
AI-аналитика через Groq API (Llama 3.3).

Анализирует результаты тестов ученика и формирует:
- Текстовые рекомендации по слабым темам
- Мотивационные сообщения
- Персонализированные советы для улучшения знаний
"""

from groq import AsyncGroq
from backend.config import GROQ_API_KEY

client = AsyncGroq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


async def generate_recommendations(user_data: dict) -> dict:
    """
    Генерирует AI-рекомендации на основе данных ученика.
    
    Args:
        user_data: словарь с полями knowledge, quiz_history, full_name
    
    Returns:
        dict с полями: summary, recommendations, motivation
    """
    if not client:
        return {
            "summary": "AI-аналитика недоступна (нет ключа Groq).",
            "recommendations": [],
            "motivation": "Продолжай учиться! 💪"
        }

    knowledge = user_data.get("current_knowledge", {})
    history = user_data.get("quiz_history", [])
    name = user_data.get("full_name", "Ученик")

    if not history:
        return {
            "summary": f"{name}, ты ещё не прошёл ни одного теста.",
            "recommendations": ["Начни с первого урока по Химии!"],
            "motivation": "Каждый мастер когда-то был новичком. Начни сейчас! 🚀"
        }

    # Формируем промпт для ИИ
    tests_info = []
    for h in history[-10:]:  # Последние 10 тестов
        pct = h.get("percentage", 0)
        title = h.get("lesson_title", f"Урок {h.get('lesson_id', '?')}")
        tests_info.append(f"- {title}: {pct}%")

    avg_score = sum(h.get("percentage", 0) for h in history) / len(history)

    prompt = f"""Ты — учебный ассистент платформы ALP (Aqbobek Learning Platform) для учеников IT-лицея.

Ученик: {name}
Средний балл: {avg_score:.0f}%
Количество пройденных тестов: {len(history)}

Последние результаты тестов:
{chr(10).join(tests_info)}

Уровень знаний по предметам: {knowledge}

Задание:
1. Напиши КРАТКИЙ анализ (2-3 предложения) общего уровня знаний ученика.
2. Дай 2-3 КОНКРЕТНЫЕ рекомендации, какие темы подтянуть и как.
3. Напиши короткую мотивационную фразу (1 предложение).

Формат ответа — строго JSON:
{{"summary": "...", "recommendations": ["...", "..."], "motivation": "..."}}

ВАЖНО: отвечай ТОЛЬКО JSON, без markdown, без пояснений. На русском языке."""

    try:
        response = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=500,
        )

        text = response.choices[0].message.content.strip()

        # Пробуем распарсить JSON
        import json
        # Убираем markdown-обёртку если есть
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]
        
        result = json.loads(text)

        # Проверяем структуру
        return {
            "summary": result.get("summary", "Анализ недоступен."),
            "recommendations": result.get("recommendations", []),
            "motivation": result.get("motivation", "Удачи! 🌟")
        }
    except Exception as e:
        print(f"[AI Analytics Error] {e}")
        # Фоллбэк — простая аналитика без AI
        weak = [h for h in history if h.get("percentage", 0) < 60]
        recs = []
        if weak:
            for w in weak[:3]:
                title = w.get("lesson_title", f"Урок {w.get('lesson_id', '?')}")
                recs.append(f"Повтори тему «{title}» — твой результат {w.get('percentage', 0)}%")
        else:
            recs.append("Отличная работа! Попробуй пройти тесты ещё раз для закрепления.")

        return {
            "summary": f"Средний балл: {avg_score:.0f}%. {'Нужно подтянуть некоторые темы.' if avg_score < 70 else 'Хорошие результаты!'}",
            "recommendations": recs,
            "motivation": "Не останавливайся на достигнутом! 💪"
        }


async def generate_lab_reaction(element1: str, element2: str) -> dict:
    """
    Генерирует описание химической реакции через AI.
    """
    if not client:
        return {
            "reaction": f"{element1} + {element2} → ?",
            "description": "AI недоступен для генерации реакции.",
            "color": "#888888"
        }

    prompt = f"""Ты — учитель химии. Ученик смешивает два элемента: {element1} и {element2}.

Опиши что произойдёт. Ответь строго JSON:
{{"reaction": "формула реакции", "description": "краткое описание (1-2 предложения, интересно для школьника)", "color": "hex цвет реакции", "is_dangerous": true/false}}

Только JSON, без markdown."""

    try:
        response = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=200,
        )

        text = response.choices[0].message.content.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]

        import json
        return json.loads(text)
    except Exception as e:
        print(f"[AI Lab Error] {e}")
        return {
            "reaction": f"{element1} + {element2} → ?",
            "description": "Не удалось определить реакцию.",
            "color": "#888888"
        }

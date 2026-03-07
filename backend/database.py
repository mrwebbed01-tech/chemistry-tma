"""
База данных ALP — все таблицы и CRUD-операции.

Таблицы:
- users: ученики (профиль, знания, настройки)
- subjects: предметы (Химия, и т.д.)
- lessons: уроки внутри предмета
- questions: вопросы теста к уроку
- moderation_queue: очередь на модерацию
"""

import aiosqlite
import json
import random
import string
from datetime import datetime
from backend.config import DB_PATH, KNOWLEDGE_WEIGHT


# ==========================================
# Создание таблиц
# ==========================================

async def create_tables():
    async with aiosqlite.connect(DB_PATH) as db:
        # Таблица пользователей
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                uid TEXT UNIQUE NOT NULL,
                username TEXT DEFAULT '',
                full_name TEXT DEFAULT '',
                class_name TEXT DEFAULT '',
                avatar_url TEXT DEFAULT '',
                is_approved INTEGER DEFAULT 0,
                is_moderator INTEGER DEFAULT 0,
                current_knowledge TEXT DEFAULT '{}',
                quiz_history TEXT DEFAULT '[]',
                theme TEXT DEFAULT 'dark',
                language TEXT DEFAULT 'ru',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Таблица предметов
        await db.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                icon TEXT DEFAULT '',
                is_active INTEGER DEFAULT 1
            )
        """)

        # Таблица уроков
        await db.execute("""
            CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                video_url TEXT DEFAULT '',
                order_num INTEGER DEFAULT 0,
                FOREIGN KEY (subject_id) REFERENCES subjects(id)
            )
        """)

        # Таблица вопросов
        await db.execute("""
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lesson_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                options TEXT NOT NULL,
                correct_index INTEGER NOT NULL,
                FOREIGN KEY (lesson_id) REFERENCES lessons(id)
            )
        """)

        # Очередь модерации
        await db.execute("""
            CREATE TABLE IF NOT EXISTS moderation_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                reviewed_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        await db.commit()


# ==========================================
# Генерация уникального ID (ALP-XXXX)
# ==========================================

def generate_uid():
    chars = string.ascii_uppercase + string.digits
    code = ''.join(random.choices(chars, k=4))
    return f"ALP-{code}"


# ==========================================
# CRUD: Пользователи
# ==========================================

async def register_user(telegram_id: int, username: str, full_name: str, class_name: str) -> dict:
    """Регистрирует нового пользователя и добавляет в очередь модерации."""
    uid = generate_uid()
    async with aiosqlite.connect(DB_PATH) as db:
        # Проверяем, не зарегистрирован ли уже
        cursor = await db.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
        existing = await cursor.fetchone()
        if existing:
            return {"error": "already_registered"}

        # Создаём пользователя
        cursor = await db.execute(
            """INSERT INTO users (telegram_id, uid, username, full_name, class_name)
               VALUES (?, ?, ?, ?, ?)""",
            (telegram_id, uid, username, full_name, class_name)
        )
        user_id = cursor.lastrowid

        # Добавляем в очередь модерации
        await db.execute(
            "INSERT INTO moderation_queue (user_id) VALUES (?)",
            (user_id,)
        )
        await db.commit()

    return {"uid": uid, "user_id": user_id}


async def get_user(telegram_id: int) -> dict | None:
    """Возвращает данные пользователя по Telegram ID."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        user = dict(row)
        user["current_knowledge"] = json.loads(user["current_knowledge"])
        user["quiz_history"] = json.loads(user["quiz_history"])
        return user


async def update_user(telegram_id: int, **kwargs) -> bool:
    """Обновляет поля пользователя (ник, аватар, тема, язык)."""
    allowed = {"username", "avatar_url", "theme", "language"}
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if not updates:
        return False

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [telegram_id]

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE users SET {set_clause} WHERE telegram_id = ?", values)
        await db.commit()
    return True


# ==========================================
# CRUD: Предметы и Уроки
# ==========================================

async def get_subjects() -> list:
    """Список всех предметов."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM subjects ORDER BY id")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_lessons(subject_id: int) -> list:
    """Уроки по предмету."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM lessons WHERE subject_id = ? ORDER BY order_num",
            (subject_id,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_lesson(lesson_id: int) -> dict | None:
    """Детали одного урока."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_questions(lesson_id: int) -> list:
    """Вопросы теста для урока."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM questions WHERE lesson_id = ? ORDER BY id",
            (lesson_id,)
        )
        rows = await cursor.fetchall()
        result = []
        for r in rows:
            q = dict(r)
            q["options"] = json.loads(q["options"])
            result.append(q)
        return result


# ==========================================
# Квиз: сохранение результата + EMA
# ==========================================

async def submit_quiz(telegram_id: int, lesson_id: int, score: int, max_score: int) -> dict:
    """Сохраняет результат теста и пересчитывает уровень знаний."""
    user = await get_user(telegram_id)
    if not user:
        return {"error": "user_not_found"}

    # Получаем предмет урока
    lesson = await get_lesson(lesson_id)
    if not lesson:
        return {"error": "lesson_not_found"}

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT s.name FROM subjects s JOIN lessons l ON l.subject_id = s.id WHERE l.id = ?",
            (lesson_id,)
        )
        subject_row = await cursor.fetchone()
        subject_name = subject_row["name"] if subject_row else "unknown"

    # Вычисляем S_new
    s_new = score / max_score if max_score > 0 else 0

    # Обновляем знания по формуле EMA
    knowledge = user["current_knowledge"]
    if subject_name in knowledge:
        l_old = knowledge[subject_name]
        l_new = (s_new * KNOWLEDGE_WEIGHT) + (l_old * (1 - KNOWLEDGE_WEIGHT))
    else:
        l_new = s_new  # Первый тест

    knowledge[subject_name] = round(l_new, 4)

    # Обновляем историю квизов
    history = user["quiz_history"]
    history.append({
        "lesson_id": lesson_id,
        "lesson_title": lesson["title"],
        "score": score,
        "max_score": max_score,
        "percentage": round(s_new * 100),
        "date": datetime.now().isoformat()
    })

    # Сохраняем в БД
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET current_knowledge = ?, quiz_history = ? WHERE telegram_id = ?",
            (json.dumps(knowledge), json.dumps(history, ensure_ascii=False), telegram_id)
        )
        await db.commit()

    return {
        "score": score,
        "max_score": max_score,
        "percentage": round(s_new * 100),
        "knowledge_level": knowledge,
        "new_level": round(l_new * 100)
    }


# ==========================================
# Модерация
# ==========================================

async def get_pending_users() -> list:
    """Список пользователей, ожидающих модерации."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT u.*, m.id as mod_id, m.status
            FROM users u
            JOIN moderation_queue m ON m.user_id = u.id
            WHERE m.status = 'pending'
            ORDER BY m.created_at
        """)
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def approve_user(user_id: int, moderator_tg_id: int) -> bool:
    """Модератор одобряет пользователя."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_approved = 1 WHERE id = ?", (user_id,))
        await db.execute(
            "UPDATE moderation_queue SET status = 'approved', reviewed_by = ? WHERE user_id = ?",
            (moderator_tg_id, user_id)
        )
        await db.commit()
    return True


async def reject_user(user_id: int, moderator_tg_id: int) -> bool:
    """Модератор отклоняет пользователя."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE moderation_queue SET status = 'rejected', reviewed_by = ? WHERE user_id = ?",
            (moderator_tg_id, user_id)
        )
        await db.commit()
    return True


async def set_moderator(telegram_id: int) -> bool:
    """Назначает пользователя модератором."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_moderator = 1 WHERE telegram_id = ?", (telegram_id,))
        await db.commit()
    return True


async def get_all_moderators() -> list:
    """Возвращает список всех модераторов."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE is_moderator = 1")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_user_by_id(user_id: int) -> dict | None:
    """Возвращает данные пользователя по внутреннему ID."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        user = dict(row)
        user["current_knowledge"] = json.loads(user["current_knowledge"])
        user["quiz_history"] = json.loads(user["quiz_history"])
        return user


# ==========================================
# Заполнение начальными данными
# ==========================================

async def seed_data(content_path: str):
    """Загружает предметы, уроки и вопросы из JSON-файла."""
    import os
    if not os.path.exists(content_path):
        return

    with open(content_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    async with aiosqlite.connect(DB_PATH) as db:
        # Проверяем, есть ли уже данные
        cursor = await db.execute("SELECT COUNT(*) FROM subjects")
        count = (await cursor.fetchone())[0]
        if count > 0:
            return  # Данные уже есть

        for subject in data["subjects"]:
            cursor = await db.execute(
                "INSERT INTO subjects (name, icon, is_active) VALUES (?, ?, ?)",
                (subject["name"], subject["icon"], subject.get("is_active", 1))
            )
            subject_id = cursor.lastrowid

            for i, lesson in enumerate(subject.get("lessons", [])):
                cursor = await db.execute(
                    """INSERT INTO lessons (subject_id, title, description, video_url, order_num)
                       VALUES (?, ?, ?, ?, ?)""",
                    (subject_id, lesson["title"], lesson["description"],
                     lesson.get("video_url", ""), i + 1)
                )
                lesson_id = cursor.lastrowid

                for q in lesson.get("questions", []):
                    await db.execute(
                        """INSERT INTO questions (lesson_id, text, options, correct_index)
                           VALUES (?, ?, ?, ?)""",
                        (lesson_id, q["text"], json.dumps(q["options"], ensure_ascii=False),
                         q["correct_index"])
                    )

        await db.commit()

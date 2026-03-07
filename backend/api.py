"""
FastAPI сервер — все API эндпоинты платформы ALP.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional

from backend.database import (
    create_tables, seed_data, register_user, get_user, update_user,
    get_subjects, get_lessons, get_lesson, get_questions, submit_quiz,
    get_pending_users, approve_user, reject_user, set_moderator
)
from backend.ai_analytics import generate_recommendations, generate_lab_reaction

app = FastAPI(title="ALP API", version="1.0")

# Разрешаем запросы со всех доменов (для GitHub Pages -> наш сервер)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# Модели запросов
# ==========================================

class RegisterRequest(BaseModel):
    telegram_id: int
    username: str
    full_name: str
    class_name: str

class UpdateUserRequest(BaseModel):
    username: Optional[str] = None
    avatar_url: Optional[str] = None
    theme: Optional[str] = None
    language: Optional[str] = None

class QuizSubmitRequest(BaseModel):
    telegram_id: int
    lesson_id: int
    score: int
    max_score: int

class ModerateRequest(BaseModel):
    user_id: int
    moderator_tg_id: int


# ==========================================
# Стартап
# ==========================================

@app.on_event("startup")
async def startup():
    await create_tables()
    content_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "content", "chemistry.json")
    await seed_data(content_path)


# ==========================================
# Frontend static files
# ==========================================

TMA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tma")

@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(TMA_DIR, "index.html"))

app.mount("/css", StaticFiles(directory=os.path.join(TMA_DIR, "css")), name="css")
app.mount("/js", StaticFiles(directory=os.path.join(TMA_DIR, "js")), name="js")


# ==========================================
# Пользователи
# ==========================================

@app.post("/api/register")
async def api_register(req: RegisterRequest):
    result = await register_user(req.telegram_id, req.username, req.full_name, req.class_name)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result

@app.get("/api/user/{telegram_id}")
async def api_get_user(telegram_id: int):
    user = await get_user(telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="user_not_found")
    return user

@app.put("/api/user/{telegram_id}")
async def api_update_user(telegram_id: int, req: UpdateUserRequest):
    updates = req.dict(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="no_fields")
    await update_user(telegram_id, **updates)
    return {"ok": True}


# ==========================================
# Предметы и Уроки
# ==========================================

@app.get("/api/subjects")
async def api_subjects():
    return await get_subjects()

@app.get("/api/lessons/{subject_id}")
async def api_lessons(subject_id: int):
    return await get_lessons(subject_id)

@app.get("/api/lesson/{lesson_id}")
async def api_lesson(lesson_id: int):
    lesson = await get_lesson(lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="lesson_not_found")
    questions = await get_questions(lesson_id)
    lesson["questions"] = questions
    return lesson


# ==========================================
# Квиз
# ==========================================

@app.post("/api/quiz/submit")
async def api_quiz_submit(req: QuizSubmitRequest):
    result = await submit_quiz(req.telegram_id, req.lesson_id, req.score, req.max_score)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


# ==========================================
# AI Аналитика
# ==========================================

@app.get("/api/analytics/{telegram_id}")
async def api_analytics(telegram_id: int):
    user = await get_user(telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="user_not_found")

    knowledge = user["current_knowledge"]
    history = user["quiz_history"]

    # Находим слабые уроки (< 60%)
    weak_lessons = [h for h in history if h.get("percentage", 0) < 60]

    # Лучшие уроки (>= 80%)
    strong_lessons = [h for h in history if h.get("percentage", 0) >= 80]

    # AI-рекомендации
    ai_data = await generate_recommendations(user)

    return {
        "knowledge": knowledge,
        "history": history,
        "weak_lessons": weak_lessons,
        "strong_lessons": strong_lessons,
        "total_tests": len(history),
        "average_score": round(
            sum(h.get("percentage", 0) for h in history) / len(history)
        ) if history else 0,
        "ai_summary": ai_data["summary"],
        "ai_recommendations": ai_data["recommendations"],
        "ai_motivation": ai_data["motivation"]
    }


# ==========================================
# Лаборатория
# ==========================================

@app.get("/api/lab/reaction")
async def api_lab_reaction(element1: str, element2: str):
    result = await generate_lab_reaction(element1, element2)
    return result


# ==========================================
# Модерация
# ==========================================

@app.get("/api/moderation/pending")
async def api_pending():
    return await get_pending_users()

@app.post("/api/moderation/approve")
async def api_approve(req: ModerateRequest):
    await approve_user(req.user_id, req.moderator_tg_id)
    return {"ok": True}

@app.post("/api/moderation/reject")
async def api_reject(req: ModerateRequest):
    await reject_user(req.user_id, req.moderator_tg_id)
    return {"ok": True}

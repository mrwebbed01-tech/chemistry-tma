"""
Telegram бот ALP — aiogram 3.x

Команды:
    /start — Открывает TMA через WebApp-кнопку
    /profile — Показывает краткий профиль ученика
    /set_moderator <telegram_id> — Назначает модератора (только для админов)

Модерация:
    При новой регистрации бот уведомляет всех модераторов.
    Модератор одобряет или отклоняет через inline-кнопки.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import asyncio
import logging

from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    WebAppInfo, MenuButtonWebApp
)
from aiogram.filters import Command, CommandStart
from aiogram.enums import ParseMode

from backend.config import BOT_TOKEN, WEBAPP_URL
from backend.database import (
    get_user, get_pending_users, approve_user, reject_user,
    set_moderator, create_tables
)

logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
router = Router()
dp.include_router(router)

# ID администратора (первый кто запустит /set_moderator сам себя)
ADMIN_IDS = set()


# ==========================================
# /start — Главная кнопка WebApp
# ==========================================

@router.message(CommandStart())
async def cmd_start(message: Message):
    """Приветствие + кнопка для открытия Mini App."""
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📚 Открыть ALP",
            web_app=WebAppInfo(url=WEBAPP_URL)
        )],
    ])

    await message.answer(
        "Привет! 👋\n\n"
        "Я — бот <b>Aqbobek Learning Platform</b>.\n"
        "Нажми кнопку ниже, чтобы открыть учебную платформу!\n\n"
        "📖 Уроки • 🧪 Тесты • 📊 AI-аналитика • ⚗️ Лаборатория",
        reply_markup=kb
    )

    # Устанавливаем кнопку в меню бота
    try:
        await bot.set_chat_menu_button(
            chat_id=message.chat.id,
            menu_button=MenuButtonWebApp(
                text="📚 ALP",
                web_app=WebAppInfo(url=WEBAPP_URL)
            )
        )
    except Exception as e:
        logger.warning(f"Не удалось установить menu button: {e}")


# ==========================================
# /profile — Профиль ученика
# ==========================================

@router.message(Command("profile"))
async def cmd_profile(message: Message):
    """Показывает профиль ученика прямо в чате."""
    user = await get_user(message.from_user.id)
    
    if not user:
        await message.answer(
            "❌ Ты ещё не зарегистрирован.\n"
            "Открой приложение через /start и пройди регистрацию."
        )
        return

    status = "✅ Подтверждён" if user["is_approved"] else "⏳ Ожидает модерации"
    knowledge = user.get("current_knowledge", {})
    
    # Формируем строку знаний
    knowledge_text = ""
    if knowledge:
        for subject, level in knowledge.items():
            bar_len = int(level * 10)
            bar = "█" * bar_len + "░" * (10 - bar_len)
            knowledge_text += f"  {subject}: {bar} {level*100:.0f}%\n"
    else:
        knowledge_text = "  Пока нет данных\n"

    tests_count = len(user.get("quiz_history", []))

    await message.answer(
        f"👤 <b>Профиль</b>\n\n"
        f"🆔 {user['uid']}\n"
        f"📛 {user['full_name']}\n"
        f"🏫 Класс: {user['class_name']}\n"
        f"📊 Статус: {status}\n"
        f"📝 Тестов пройдено: {tests_count}\n\n"
        f"📈 <b>Уровень знаний:</b>\n{knowledge_text}"
    )


# ==========================================
# /set_moderator — Назначение модератора
# ==========================================

@router.message(Command("set_moderator"))
async def cmd_set_moderator(message: Message):
    """Назначает пользователя модератором."""
    args = message.text.split()
    
    if len(args) < 2:
        await message.answer(
            "Использование: <code>/set_moderator &lt;telegram_id&gt;</code>\n"
            "Пример: <code>/set_moderator 123456789</code>"
        )
        return

    try:
        target_id = int(args[1])
    except ValueError:
        await message.answer("❌ Неверный формат ID. Используйте число.")
        return

    await set_moderator(target_id)
    ADMIN_IDS.add(target_id)
    await message.answer(
        f"✅ Пользователь <code>{target_id}</code> назначен модератором."
    )


# ==========================================
# Уведомление модераторов о новой заявке
# ==========================================

async def notify_moderators_new_registration(user_data: dict):
    """
    Вызывается из API при регистрации нового пользователя.
    Отправляет всех модераторам уведомление с кнопками.
    """
    from backend.database import get_all_moderators
    
    moderators = await get_all_moderators()
    if not moderators:
        logger.warning("Нет модераторов для уведомления!")
        return

    user_id = user_data["id"]
    full_name = user_data["full_name"]
    class_name = user_data["class_name"]
    username = user_data.get("username", "—")

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_{user_id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{user_id}"),
        ]
    ])

    text = (
        "📋 <b>Новая заявка на регистрацию!</b>\n\n"
        f"👤 {full_name}\n"
        f"🏫 Класс: {class_name}\n"
        f"📝 Ник: @{username}\n\n"
        "Одобрить или отклонить?"
    )

    for mod in moderators:
        try:
            await bot.send_message(mod["telegram_id"], text, reply_markup=kb)
        except Exception as e:
            logger.error(f"Не удалось уведомить модератора {mod['telegram_id']}: {e}")


# ==========================================
# Кнопки модерации (callback)
# ==========================================

@router.callback_query(F.data.startswith("approve_"))
async def on_approve(callback: CallbackQuery):
    """Модератор одобряет заявку."""
    user_id = int(callback.data.split("_")[1])
    moderator_tg_id = callback.from_user.id

    await approve_user(user_id, moderator_tg_id)

    await callback.message.edit_text(
        callback.message.text + f"\n\n✅ <b>Одобрено</b> модератором"
    )
    await callback.answer("Заявка одобрена! ✅")

    # Уведомляем ученика
    try:
        from backend.database import get_user_by_id
        user = await get_user_by_id(user_id)
        if user:
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="📚 Открыть ALP",
                    web_app=WebAppInfo(url=WEBAPP_URL)
                )]
            ])
            await bot.send_message(
                user["telegram_id"],
                "🎉 <b>Твоя заявка одобрена!</b>\n\n"
                "Добро пожаловать в ALP! Открой приложение и начни учиться.",
                reply_markup=kb
            )
    except Exception as e:
        logger.error(f"Не удалось уведомить ученика: {e}")


@router.callback_query(F.data.startswith("reject_"))
async def on_reject(callback: CallbackQuery):
    """Модератор отклоняет заявку."""
    user_id = int(callback.data.split("_")[1])
    moderator_tg_id = callback.from_user.id

    await reject_user(user_id, moderator_tg_id)

    await callback.message.edit_text(
        callback.message.text + f"\n\n❌ <b>Отклонено</b> модератором"
    )
    await callback.answer("Заявка отклонена ❌")

    # Уведомляем ученика
    try:
        from backend.database import get_user_by_id
        user = await get_user_by_id(user_id)
        if user:
            await bot.send_message(
                user["telegram_id"],
                "😔 <b>Твоя заявка отклонена.</b>\n\n"
                "Обратись к учителю за подробностями."
            )
    except Exception as e:
        logger.error(f"Не удалось уведомить ученика: {e}")


# ==========================================
# Запуск бота
# ==========================================

async def start_bot():
    """Запускает polling бота."""
    logger.info("🤖 Бот ALP запущен!")
    await create_tables()
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(start_bot())

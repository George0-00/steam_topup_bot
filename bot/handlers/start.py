from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message

from bot.keyboards import language_keyboard, main_menu_keyboard
from bot.locales import get_text
from db.repository import Repository

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, repo: Repository) -> None:
    user = await repo.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    lang = user.language

    await message.answer(get_text("welcome", lang), reply_markup=main_menu_keyboard(lang))


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery, repo: Repository) -> None:
    lang = callback.data.split(":")[1]
    await repo.set_user_language(callback.from_user.id, lang)
    await callback.message.edit_text(get_text("language_set", lang))
    await callback.message.answer(get_text("main_menu", lang), reply_markup=main_menu_keyboard(lang))
    await callback.answer()


@router.message(F.text.in_({"🌐 Язык", "🌐 Language"}))
async def change_language(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await message.answer(get_text("choose_language", lang), reply_markup=language_keyboard())

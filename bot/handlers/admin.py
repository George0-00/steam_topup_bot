import asyncio
import logging
from datetime import datetime, timedelta, timezone

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.filters.admin import IsAdminFilter
from bot.keyboards import admin_order_keyboard, admin_panel_keyboard, admin_settings_keyboard, main_menu_keyboard
from bot.locales import get_text
from bot.states import AdminStates
from config.settings import get_settings
from db.models import OrderStatus
from db.repository import Repository
from services.order_processor import OrderProcessor
from services.platega import PlategaService
from services.settings_service import SettingsService
from services.steam import SteamService

logger = logging.getLogger(__name__)
router = Router()
settings = get_settings()


def _status_label(status: str, lang: str) -> str:
    return get_text(f"status_labels.{status}", lang)


async def _format_orders(orders, lang: str) -> str:
    if not orders:
        return get_text("admin.no_orders", lang)
    lines = []
    for order in orders:
        lines.append(
            f"#{order.id} | {order.steam_login} | {order.total_amount} {order.currency} | "
            f"{_status_label(order.status, lang)} | {order.created_at.strftime('%d.%m.%Y %H:%M')}"
        )
    return "\n".join(lines)


@router.message(Command("admin"), IsAdminFilter())
async def admin_panel(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await message.answer(get_text("admin.panel", lang), reply_markup=admin_panel_keyboard(lang))


@router.message(F.text.in_({"📦 Все заказы", "📦 All orders"}), IsAdminFilter())
async def admin_all_orders(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    orders = await repo.get_all_orders(limit=20)
    text = await _format_orders(orders, lang)
    await message.answer(text)
    for order in orders[:5]:
        await message.answer(
            get_text(
                "order_status",
                lang,
                order_id=order.id,
                login=order.steam_login,
                amount=order.total_amount,
                currency=order.currency,
                status=_status_label(order.status, lang),
                created_at=order.created_at.strftime("%d.%m.%Y %H:%M"),
            ),
            reply_markup=admin_order_keyboard(lang, order.id),
            parse_mode="Markdown",
        )


@router.message(F.text.in_({"✅ Успешные", "✅ Successful"}), IsAdminFilter())
async def admin_success_orders(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    orders = await repo.get_orders_by_status(OrderStatus.COMPLETED.value)
    await message.answer(await _format_orders(orders, lang))


@router.message(F.text.in_({"❌ Неуспешные", "❌ Failed"}), IsAdminFilter())
async def admin_failed_orders(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    failed = await repo.get_orders_by_status(OrderStatus.FAILED.value)
    cancelled = await repo.get_orders_by_status(OrderStatus.CANCELLED.value)
    expired = await repo.get_orders_by_status(OrderStatus.EXPIRED.value)
    orders = failed + cancelled + expired
    await message.answer(await _format_orders(orders, lang))


@router.message(F.text.in_({"📊 Статистика", "📊 Statistics"}), IsAdminFilter())
async def admin_stats(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    settings_svc = SettingsService(repo)
    currency = await settings_svc.get_currency()
    since = datetime.now(timezone.utc) - timedelta(hours=24)

    await message.answer(
        get_text(
            "admin.stats",
            lang,
            orders=await repo.count_orders(),
            users=await repo.count_users(),
            new_users=await repo.count_users_since(since),
            turnover=await repo.sum_turnover(),
            profit=await repo.sum_profit(),
            currency=currency,
        )
    )


@router.message(F.text.in_({"⚙️ Настройки", "⚙️ Settings"}), IsAdminFilter())
async def admin_settings(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    settings_svc = SettingsService(repo)
    currency = await settings_svc.get_currency()
    await message.answer(
        get_text(
            "admin.settings",
            lang,
            commission=await settings_svc.get_commission_percent(),
            min_amount=await settings_svc.get_min_amount(),
            max_amount=await settings_svc.get_max_amount(),
            currency=currency,
        ),
        reply_markup=admin_settings_keyboard(lang),
    )


@router.callback_query(F.data.startswith("admin:set:"), IsAdminFilter())
async def admin_set_setting(callback: CallbackQuery, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(callback.from_user.id)
    lang = user.language if user else "ru"
    setting = callback.data.split(":")[2]

    prompts = {
        "commission": ("admin.enter_commission", AdminStates.set_commission),
        "min": ("admin.enter_min_amount", AdminStates.set_min_amount),
        "max": ("admin.enter_max_amount", AdminStates.set_max_amount),
    }
    prompt_key, state_obj = prompts[setting]
    await state.set_state(state_obj)
    await callback.message.answer(get_text(prompt_key, lang))
    await callback.answer()


@router.message(AdminStates.set_commission, IsAdminFilter())
async def save_commission(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    settings_svc = SettingsService(repo)
    await settings_svc.set_commission_percent(float(message.text.replace(",", ".")))
    await state.clear()
    await message.answer(get_text("admin.setting_updated", lang))


@router.message(AdminStates.set_min_amount, IsAdminFilter())
async def save_min_amount(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    settings_svc = SettingsService(repo)
    await settings_svc.set_min_amount(float(message.text.replace(",", ".")))
    await state.clear()
    await message.answer(get_text("admin.setting_updated", lang))


@router.message(AdminStates.set_max_amount, IsAdminFilter())
async def save_max_amount(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    settings_svc = SettingsService(repo)
    await settings_svc.set_max_amount(float(message.text.replace(",", ".")))
    await state.clear()
    await message.answer(get_text("admin.setting_updated", lang))


@router.message(F.text.in_({"📢 Рассылка", "📢 Broadcast"}), IsAdminFilter())
async def admin_broadcast_start(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await state.set_state(AdminStates.broadcast)
    await message.answer(get_text("admin.enter_broadcast", lang))


@router.message(AdminStates.broadcast, IsAdminFilter())
async def admin_broadcast_send(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    user_ids = await repo.get_all_user_telegram_ids()
    sent = 0
    failed = 0
    for telegram_id in user_ids:
        try:
            await message.bot.send_message(telegram_id, message.text)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    await state.clear()
    await message.answer(get_text("admin.broadcast_done", lang, sent=sent, failed=failed))


@router.callback_query(F.data.startswith("admin:complete:"), IsAdminFilter())
async def admin_complete_order(callback: CallbackQuery, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(callback.from_user.id)
    lang = user.language if user else "ru"
    order_id = int(callback.data.split(":")[2])

    processor = OrderProcessor(
        repo,
        SteamService(settings.steam_api_url, settings.steam_api_key),
        PlategaService(settings.platega_merchant_id, settings.platega_secret),
        callback.bot,
    )
    ok = await processor.manual_complete(order_id)
    text = get_text("admin.order_action_done" if ok else "admin.order_action_failed", lang)
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data.startswith("admin:cancel:"), IsAdminFilter())
async def admin_cancel_order(callback: CallbackQuery, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(callback.from_user.id)
    lang = user.language if user else "ru"
    order_id = int(callback.data.split(":")[2])

    processor = OrderProcessor(
        repo,
        SteamService(settings.steam_api_url, settings.steam_api_key),
        PlategaService(settings.platega_merchant_id, settings.platega_secret),
        callback.bot,
    )
    ok = await processor.manual_cancel(order_id)
    text = get_text("admin.order_action_done" if ok else "admin.order_action_failed", lang)
    await callback.message.answer(text)
    await callback.answer()


@router.message(F.text.in_({"◀️ Назад", "◀️ Back"}), IsAdminFilter())
async def admin_back(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await message.answer(get_text("main_menu", lang), reply_markup=main_menu_keyboard(lang))

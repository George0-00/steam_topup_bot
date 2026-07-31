import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.keyboards import cancel_keyboard, confirm_keyboard, main_menu_keyboard, pay_keyboard
from bot.locales import get_text
from bot.states import OrderStates
from config.settings import get_settings
from db.repository import Repository
from services.platega import PlategaService
from services.settings_service import SettingsService
from services.steam import SteamService

logger = logging.getLogger(__name__)
router = Router()
settings = get_settings()


def _status_label(status: str, lang: str) -> str:
    return get_text(f"status_labels.{status}", lang)


@router.message(F.text.in_({"💳 Пополнить Steam", "💳 Top up Steam"}))
async def start_topup(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await state.set_state(OrderStates.steam_login)
    await message.answer(get_text("enter_steam_login", lang), reply_markup=cancel_keyboard(lang), parse_mode="Markdown")


@router.message(OrderStates.steam_login, F.text.in_({"❌ Отмена", "❌ Cancel"}))
async def cancel_from_login(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await state.clear()
    await message.answer(get_text("order_cancelled", lang), reply_markup=main_menu_keyboard(lang))


@router.message(OrderStates.steam_login)
async def process_steam_login(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"

    steam = SteamService(settings.steam_api_url, settings.steam_api_key)
    account = await steam.resolve_account(message.text)

    if not account.valid:
        await message.answer(get_text("invalid_steam_login", lang))
        return

    region = account.region or get_text("steam_region_unknown", lang)
    await state.update_data(steam_login=account.login, steam_region=account.region)
    await state.set_state(OrderStates.amount)

    settings_svc = SettingsService(repo)
    currency = await settings_svc.get_currency()
    min_amount = await settings_svc.get_min_amount()
    max_amount = await settings_svc.get_max_amount()

    await message.answer(
        get_text("steam_account_found", lang, login=account.login, region=region),
        parse_mode="Markdown",
    )
    await message.answer(
        get_text("enter_amount", lang, currency=currency, min_amount=min_amount, max_amount=max_amount),
        reply_markup=cancel_keyboard(lang),
    )


@router.message(OrderStates.amount, F.text.in_({"❌ Отмена", "❌ Cancel"}))
async def cancel_from_amount(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await state.clear()
    await message.answer(get_text("order_cancelled", lang), reply_markup=main_menu_keyboard(lang))


@router.message(OrderStates.amount)
async def process_amount(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    settings_svc = SettingsService(repo)
    currency = await settings_svc.get_currency()

    try:
        amount = float(message.text.replace(",", ".").strip())
    except ValueError:
        await message.answer(get_text("invalid_amount", lang))
        return

    error = await settings_svc.validate_amount(amount)
    if error:
        if error.startswith("min_amount"):
            min_amount = await settings_svc.get_min_amount()
            await message.answer(get_text("amount_too_low", lang, min_amount=min_amount, currency=currency))
        else:
            max_amount = await settings_svc.get_max_amount()
            await message.answer(get_text("amount_too_high", lang, max_amount=max_amount, currency=currency))
        return

    commission, total = await settings_svc.calculate_total(amount)
    commission_percent = await settings_svc.get_commission_percent()
    data = await state.get_data()

    await state.update_data(amount=amount, commission=commission, total=total)
    await state.set_state(OrderStates.confirm)

    region = data.get("steam_region") or get_text("steam_region_unknown", lang)
    await message.answer(
        get_text(
            "order_summary",
            lang,
            login=data["steam_login"],
            region=region,
            amount=amount,
            currency=currency,
            commission_percent=commission_percent,
            commission=commission,
            total=total,
        ),
        reply_markup=confirm_keyboard(lang),
        parse_mode="Markdown",
    )


@router.message(OrderStates.confirm, F.text.in_({"❌ Отмена", "❌ Cancel"}))
async def cancel_from_confirm(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await state.clear()
    await message.answer(get_text("order_cancelled", lang), reply_markup=main_menu_keyboard(lang))


@router.message(OrderStates.confirm, F.text.in_({"✅ Подтвердить", "✅ Confirm"}))
async def confirm_order(message: Message, state: FSMContext, repo: Repository) -> None:
    user = await repo.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    lang = user.language if user else "ru"
    data = await state.get_data()
    settings_svc = SettingsService(repo)
    currency = await settings_svc.get_currency()

    order = await repo.create_order(
        user_id=user.id,
        steam_login=data["steam_login"],
        steam_region=data.get("steam_region"),
        amount=data["amount"],
        commission=data["commission"],
        total_amount=data["total"],
        currency=currency,
    )
    await repo.log_operation("order_created", f"amount={data['amount']}", order.id)

    await message.answer(get_text("creating_payment", lang))

    platega = PlategaService(settings.platega_merchant_id, settings.platega_secret)
    try:
        payment = await platega.create_payment(
            amount=data["total"],
            currency=currency,
            description=f"Steam top-up #{order.id} for {data['steam_login']}",
            payload=str(order.id),
            return_url=settings.platega_return_url,
            failed_url=settings.platega_failed_url,
            user_id=str(message.from_user.id),
            user_name=message.from_user.username or str(message.from_user.id),
        )
        await repo.update_order_payment(order.id, payment.transaction_id, payment.url)
        await repo.log_operation("payment_created", f"tx={payment.transaction_id}", order.id)
    except Exception as exc:
        logger.exception("Payment creation failed for order %s", order.id)
        await repo.mark_order_failed(order.id, str(exc))
        await message.answer(get_text("payment_error", lang), reply_markup=main_menu_keyboard(lang))
        await state.clear()
        return

    await state.clear()
    await message.answer(
        get_text("payment_created", lang, order_id=order.id, total=data["total"], currency=currency),
        reply_markup=pay_keyboard(lang, payment.url),
    )
    await message.answer(get_text("main_menu", lang), reply_markup=main_menu_keyboard(lang))


@router.message(F.text.in_({"📜 История операций", "📜 Order history"}))
async def show_history(message: Message, repo: Repository) -> None:
    user = await repo.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    lang = user.language if user else "ru"
    orders = await repo.get_user_orders(user.id, limit=10)

    if not orders:
        await message.answer(get_text("history_empty", lang), reply_markup=main_menu_keyboard(lang))
        return

    lines = [get_text("history_title", lang)]
    for order in orders:
        lines.append(
            get_text(
                "history_item",
                lang,
                id=order.id,
                login=order.steam_login,
                amount=order.amount,
                currency=order.currency,
                status=_status_label(order.status, lang),
                date=order.created_at.strftime("%d.%m.%Y %H:%M"),
            )
        )
    await message.answer("\n".join(lines), reply_markup=main_menu_keyboard(lang))


@router.message(F.text.in_({"🆘 Поддержка", "🆘 Support"}))
async def show_support(message: Message, repo: Repository) -> None:
    user = await repo.get_user_by_telegram_id(message.from_user.id)
    lang = user.language if user else "ru"
    await message.answer(
        get_text("support", lang, username=settings.support_username),
        reply_markup=main_menu_keyboard(lang),
    )

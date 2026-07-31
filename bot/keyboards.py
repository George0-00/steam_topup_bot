from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from bot.locales import get_text


def main_menu_keyboard(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=get_text("btn_topup", lang))],
            [
                KeyboardButton(text=get_text("btn_history", lang)),
                KeyboardButton(text=get_text("btn_support", lang)),
            ],
            [KeyboardButton(text=get_text("btn_language", lang))],
        ],
        resize_keyboard=True,
    )


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
            ]
        ]
    )


def cancel_keyboard(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=get_text("btn_cancel", lang))]],
        resize_keyboard=True,
    )


def confirm_keyboard(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=get_text("btn_confirm", lang))],
            [KeyboardButton(text=get_text("btn_cancel", lang))],
        ],
        resize_keyboard=True,
    )


def pay_keyboard(lang: str, url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=get_text("btn_pay", lang), url=url)],
        ]
    )


def admin_panel_keyboard(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=get_text("admin.btn_orders", lang)),
                KeyboardButton(text=get_text("admin.btn_success", lang)),
            ],
            [
                KeyboardButton(text=get_text("admin.btn_failed", lang)),
                KeyboardButton(text=get_text("admin.btn_stats", lang)),
            ],
            [
                KeyboardButton(text=get_text("admin.btn_settings", lang)),
                KeyboardButton(text=get_text("admin.btn_broadcast", lang)),
            ],
            [KeyboardButton(text=get_text("btn_back", lang))],
        ],
        resize_keyboard=True,
    )


def admin_order_keyboard(lang: str, order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=get_text("admin.btn_complete", lang),
                    callback_data=f"admin:complete:{order_id}",
                ),
                InlineKeyboardButton(
                    text=get_text("admin.btn_cancel_order", lang),
                    callback_data=f"admin:cancel:{order_id}",
                ),
            ]
        ]
    )


def admin_settings_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Комиссия", callback_data="admin:set:commission")],
            [InlineKeyboardButton(text="📉 Мин. сумма", callback_data="admin:set:min")],
            [InlineKeyboardButton(text="📈 Макс. сумма", callback_data="admin:set:max")],
        ]
    )

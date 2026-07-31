#!/usr/bin/env python3
"""Generate full project documentation PDF."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "Steam_Topup_Bot_Documentation.pdf"

FONT_REGULAR = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


class DocPDF(FPDF):
    def header(self) -> None:
        if self.page_no() > 1:
            self.set_font("Arial", "B", 9)
            self.set_text_color(100, 100, 100)
            self.cell(0, 8, "Steam Top-up Bot", align="R", new_x="LMARGIN", new_y="NEXT")
            self.ln(2)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("Arial", "", 9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Страница {self.page_no()}", align="C")

    def chapter_title(self, title: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("Arial", "B", 16)
        self.set_text_color(20, 60, 120)
        self.multi_cell(self.epw, 10, title)
        self.ln(3)
        self.set_draw_color(20, 60, 120)
        self.line(self.l_margin, self.get_y(), self.l_margin + self.epw, self.get_y())
        self.ln(6)
        self.set_text_color(0, 0, 0)

    def section_title(self, title: str) -> None:
        self.ln(3)
        self.set_x(self.l_margin)
        self.set_font("Arial", "B", 13)
        self.set_text_color(40, 40, 40)
        self.multi_cell(self.epw, 8, title)
        self.ln(2)
        self.set_text_color(0, 0, 0)

    def body_text(self, text: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("Arial", "", 11)
        self.multi_cell(self.epw, 6, text)
        self.ln(2)

    def bullet(self, text: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("Arial", "", 11)
        self.multi_cell(self.epw, 6, "- " + text)
        self.ln(1)

    def code_block(self, text: str) -> None:
        self.set_fill_color(245, 245, 245)
        self.set_font("Arial", "", 10)
        for line in text.split("\n"):
            self.set_x(self.l_margin)
            self.multi_cell(self.epw, 5, "  " + line, fill=True)
        self.ln(3)


def build_pdf() -> None:
    pdf = DocPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_font("Arial", "", FONT_REGULAR)
    pdf.add_font("Arial", "B", FONT_BOLD)

    # Title page
    pdf.add_page()
    pdf.ln(40)
    pdf.set_font("Arial", "B", 28)
    pdf.set_text_color(20, 60, 120)
    pdf.multi_cell(0, 14, "Steam Top-up Bot", align="C")
    pdf.ln(5)
    pdf.set_font("Arial", "", 16)
    pdf.set_text_color(60, 60, 60)
    pdf.multi_cell(0, 10, "Полная документация проекта", align="C")
    pdf.ln(10)
    pdf.set_font("Arial", "", 12)
    pdf.multi_cell(
        0,
        7,
        "Telegram-бот для автоматического пополнения баланса Steam\n"
        "с приёмом платежей через Platega.io",
        align="C",
    )
    pdf.ln(20)
    pdf.set_font("Arial", "", 11)
    pdf.multi_cell(0, 6, "Версия документа: 1.0\nДата: 30.07.2026\nЯзык: Python 3.11+", align="C")

    # Table of contents
    pdf.add_page()
    pdf.chapter_title("Содержание")
    toc = [
        "1. Обзор проекта",
        "2. Архитектура системы",
        "3. Структура каталогов и файлов",
        "4. Компоненты и их назначение",
        "5. Сценарий работы пользователя",
        "6. Сценарий работы администратора",
        "7. Обработка платежей и заказов",
        "8. База данных",
        "9. Внешние интеграции",
        "10. Конфигурация (.env)",
        "11. Запуск проекта",
        "12. Развёртывание на сервере",
        "13. Тестирование",
        "14. Устранение неполадок",
    ]
    for item in toc:
        pdf.body_text(item)

    # 1. Overview
    pdf.add_page()
    pdf.chapter_title("1. Обзор проекта")
    pdf.body_text(
        "Steam Top-up Bot — это серверное приложение на Python, которое работает как Telegram-бот. "
        "Оно позволяет пользователям пополнять баланс аккаунтов Steam через автоматизированный сценарий: "
        "ввод логина, выбор суммы, оплата через платёжную систему Platega.io и автоматическое "
        "зачисление средств через API провайдера Steam."
    )
    pdf.section_title("1.1. Назначение")
    pdf.bullet("Приём заказов на пополнение Steam через Telegram")
    pdf.bullet("Создание платежей в Platega.io")
    pdf.bullet("Автоматическая проверка статуса оплаты")
    pdf.bullet("Автоматическое пополнение баланса Steam после оплаты")
    pdf.bullet("Администрирование через Telegram-команды (/admin)")

    pdf.section_title("1.2. Технологический стек")
    pdf.bullet("Python 3.11+ — язык программирования")
    pdf.bullet("aiogram 3 — фреймворк Telegram Bot API")
    pdf.bullet("SQLAlchemy 2 + aiosqlite — работа с базой данных SQLite")
    pdf.bullet("aiohttp — HTTP-сервер для webhook Platega")
    pdf.bullet("httpx — HTTP-клиент для Platega и Steam API")
    pdf.bullet("pydantic-settings — загрузка конфигурации из .env")
    pdf.bullet("Docker — контейнеризация для деплоя")

    pdf.section_title("1.3. Что НЕ является отдельным приложением")
    pdf.body_text(
        "Проект — единое монолитное приложение. Нет отдельного веб-сайта, мобильного приложения "
        "или desktop-клиента. Вся работа идёт через Telegram. Webhook-сервер (порт 8080) — "
        "внутренняя часть того же процесса run.py, а не отдельный сервис."
    )

    # 2. Architecture
    pdf.add_page()
    pdf.chapter_title("2. Архитектура системы")
    pdf.body_text("При запуске run.py одновременно работают три подсистемы в одном процессе:")
    pdf.section_title("2.1. Telegram Bot (aiogram)")
    pdf.body_text(
        "Подключается к Telegram через long polling. Обрабатывает сообщения пользователей "
        "и администраторов: /start, создание заказа, история, админ-панель."
    )
    pdf.section_title("2.2. Webhook-сервер (aiohttp)")
    pdf.body_text(
        "HTTP-сервер на порту 8080. Принимает POST-запросы от Platega.io при изменении "
        "статуса платежа. Эндпоинты: POST /platega/callback, GET /health."
    )
    pdf.section_title("2.3. Payment Checker (фоновая задача)")
    pdf.body_text(
        "Каждые 30 секунд опрашивает Platega API по незавершённым заказам. "
        "Резервный механизм, если webhook не дошёл."
    )
    pdf.section_title("2.4. Схема взаимодействия")
    pdf.code_block(
        "Пользователь (Telegram)\n"
        "       |\n"
        "       v\n"
        "  [run.py / aiogram]  <--->  [SQLite БД]\n"
        "       |                          ^\n"
        "       |                          |\n"
        "       v                          |\n"
        "  [Platega.io API] ---- webhook --> [aiohttp :8080]\n"
        "       |                          |\n"
        "       v                          v\n"
        "  Страница оплаты          [OrderProcessor]\n"
        "                                   |\n"
        "                                   v\n"
        "                            [Steam API Provider]"
    )

    # 3. Structure
    pdf.add_page()
    pdf.chapter_title("3. Структура каталогов и файлов")
    pdf.code_block(
        "steam_topup_bot/\n"
        "├── run.py                 # Точка входа — запуск всего приложения\n"
        "├── dev_cli.py             # Локальный симулятор без токенов\n"
        "├── requirements.txt       # Python-зависимости\n"
        "├── .env.example           # Шаблон конфигурации\n"
        "├── Dockerfile             # Образ Docker\n"
        "├── docker-compose.yml     # Оркестрация контейнера\n"
        "├── DEPLOY.md              # Инструкция по деплою\n"
        "│\n"
        "├── bot/                   # Telegram-логика\n"
        "│   ├── handlers/          # Обработчики команд и сообщений\n"
        "│   │   ├── start.py       # /start, выбор языка\n"
        "│   │   ├── order.py       # Создание заказа, история\n"
        "│   │   └── admin.py       # Админ-панель /admin\n"
        "│   ├── keyboards.py       # Клавиатуры (кнопки)\n"
        "│   ├── states.py          # FSM-состояния диалога\n"
        "│   ├── locales.py         # Загрузка переводов\n"
        "│   ├── filters/admin.py   # Фильтр доступа админа\n"
        "│   └── middlewares/db.py  # Подключение БД к каждому запросу\n"
        "│\n"
        "├── config/\n"
        "│   └── settings.py        # Настройки из .env\n"
        "│\n"
        "├── db/\n"
        "│   ├── models.py          # Модели: User, Order, BotSetting, OperationLog\n"
        "│   ├── repository.py      # Запросы к БД\n"
        "│   └── database.py        # Подключение SQLAlchemy\n"
        "│\n"
        "├── services/\n"
        "│   ├── platega.py         # API Platega.io\n"
        "│   ├── steam.py           # API провайдера Steam\n"
        "│   ├── order_processor.py # Обработка оплаты и пополнения\n"
        "│   ├── payment_checker.py # Фоновый опрос статусов\n"
        "│   ├── settings_service.py# Комиссия, min/max суммы\n"
        "│   └── mocks.py           # Заглушки для тестов\n"
        "│\n"
        "├── web/\n"
        "│   └── webhook.py         # HTTP callback от Platega\n"
        "│\n"
        "├── locales/\n"
        "│   ├── ru.json            # Русские тексты\n"
        "│   └── en.json            # Английские тексты\n"
        "│\n"
        "├── deploy/                # Примеры для production\n"
        "│   ├── nginx.conf.example\n"
        "│   └── steam-topup-bot.service\n"
        "│\n"
        "├── docs/                  # Документация\n"
        "├── tests/                 # Unit-тесты\n"
        "└── scripts/               # Вспомогательные скрипты"
    )

    # 4. Components
    pdf.add_page()
    pdf.chapter_title("4. Компоненты и их назначение")

    components = [
        ("run.py", "Главный файл. Инициализирует БД, запускает Telegram-бот, webhook-сервер и payment checker."),
        ("bot/handlers/start.py", "Команда /start, регистрация пользователя, выбор языка RU/EN."),
        ("bot/handlers/order.py", "Сценарий пополнения: логин Steam, сумма, подтверждение, оплата. История и поддержка."),
        ("bot/handlers/admin.py", "Админ-панель: заказы, статистика, настройки, рассылка, ручное управление заказами."),
        ("bot/states.py", "FSM-состояния диалога (OrderStates, AdminStates) — управляет шагами ввода данных."),
        ("bot/keyboards.py", "Reply и Inline клавиатуры для меню, подтверждения, оплаты."),
        ("bot/middlewares/db.py", "Создаёт сессию БД и Repository для каждого входящего сообщения."),
        ("config/settings.py", "Читает переменные из .env: токены, лимиты, URL webhook."),
        ("db/models.py", "Таблицы: users, orders, bot_settings, operation_logs."),
        ("db/repository.py", "Все операции с БД: создание заказов, смена статусов, статистика."),
        ("services/platega.py", "Создание платежа POST /v2/transaction/process, проверка статуса GET /transaction/{id}."),
        ("services/steam.py", "Проверка аккаунта Steam, выполнение пополнения через API провайдера."),
        ("services/order_processor.py", "Центральная логика: после оплаты выполняется пополнение Steam. Защита от дублей."),
        ("services/payment_checker.py", "Фоновый опрос pending-заказов каждые 30 сек."),
        ("services/settings_service.py", "Комиссия, min/max сумма, валидация суммы."),
        ("web/webhook.py", "Принимает callback от Platega, проверяет заголовки X-MerchantId/X-Secret."),
        ("dev_cli.py", "Тестирование полного цикла заказа в терминале без Telegram и API-ключей."),
    ]
    for name, desc in components:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "B", 11)
        pdf.multi_cell(pdf.epw, 6, name)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(pdf.epw, 6, desc)
        pdf.ln(3)

    # 5. User flow
    pdf.add_page()
    pdf.chapter_title("5. Сценарий работы пользователя")
    steps = [
        "Пользователь отправляет /start — бот регистрирует его в таблице users.",
        "Выбирает язык (RU или EN) — сохраняется в users.language.",
        "Нажимает «Пополнить Steam» — бот переходит в состояние OrderStates.steam_login.",
        "Вводит логин или URL профиля — SteamService.parse_login() извлекает логин.",
        "SteamService.resolve_account() проверяет аккаунт через API (если настроен).",
        "Вводит сумму — SettingsService.validate_amount() проверяет min/max.",
        "SettingsService.calculate_total() считает комиссию и итог.",
        "Подтверждает заказ — создаётся запись в orders со статусом pending_payment.",
        "PlategaService.create_payment() создаёт транзакцию, пользователь получает ссылку.",
        "После оплаты Platega шлёт webhook -> OrderProcessor.handle_payment_confirmed().",
        "OrderProcessor вызывает SteamService.topup() — пополнение баланса.",
        "Статус заказа -> completed, пользователь получает уведомление в Telegram.",
    ]
    for i, step in enumerate(steps, 1):
        pdf.bullet(f"{i}. {step}")

    pdf.section_title("5.1. Статусы заказа")
    pdf.code_block(
        "pending_payment  ->  Ожидает оплаты\n"
        "paid             ->  Оплата подтверждена\n"
        "processing       ->  Идёт пополнение Steam\n"
        "completed        ->  Успешно выполнен\n"
        "failed           ->  Ошибка пополнения\n"
        "cancelled        ->  Отменён\n"
        "expired          ->  Истёк срок оплаты"
    )

    # 6. Admin
    pdf.add_page()
    pdf.chapter_title("6. Сценарий работы администратора")
    pdf.body_text("Доступ только для Telegram ID из переменной ADMIN_IDS в .env.")
    admin_items = [
        ("/admin", "Открывает админ-меню с кнопками управления."),
        ("Все заказы", "Последние 20 заказов с кнопками завершить/отменить."),
        ("Успешные / Неуспешные", "Фильтрация по статусу completed / failed+cancelled+expired."),
        ("Статистика", "Количество заказов, пользователей, оборот, прибыль, новые за 24ч."),
        ("Настройки", "Изменение комиссии (%), минимальной и максимальной суммы."),
        ("Рассылка", "Отправка сообщения всем пользователям бота."),
        ("Завершить заказ", "Ручной запуск пополнения Steam (manual_complete)."),
        ("Отменить заказ", "Перевод заказа в статус cancelled."),
    ]
    for cmd, desc in admin_items:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "B", 11)
        pdf.multi_cell(pdf.epw, 6, cmd)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(pdf.epw, 6, desc)
        pdf.ln(2)

    # 7. Payment processing
    pdf.add_page()
    pdf.chapter_title("7. Обработка платежей и заказов")
    pdf.section_title("7.1. Два канала проверки оплаты")
    pdf.bullet("Webhook (основной): Platega -> POST /platega/callback -> OrderProcessor")
    pdf.bullet("Polling (резервный): PaymentChecker каждые 30 сек -> GET /transaction/{id}")

    pdf.section_title("7.2. Защита от повторной обработки")
    pdf.body_text(
        "OrderProcessor использует атомарные UPDATE в БД: mark_order_paid() меняет статус "
        "только если текущий статус pending_payment. Повторный webhook с CONFIRMED "
        "не создаст второе пополнение Steam."
    )

    pdf.section_title("7.3. Логирование")
    pdf.bullet("Файл logs/bot.log — все события приложения (RotatingFileHandler, 5 МБ x 3 файла)")
    pdf.bullet("Таблица operation_logs — ключевые действия: order_created, payment_confirmed, steam_topup_completed и др.")

    # 8. Database
    pdf.add_page()
    pdf.chapter_title("8. База данных")
    pdf.body_text("По умолчанию SQLite (файл steam_bot.db или data/steam_bot.db в Docker).")
    pdf.section_title("8.1. Таблица users")
    pdf.code_block("id | telegram_id | username | language | created_at")
    pdf.section_title("8.2. Таблица orders")
    pdf.code_block(
        "id | user_id | steam_login | steam_region | amount | commission\n"
        "total_amount | currency | status | payment_id | payment_url\n"
        "steam_order_id | error_message | created_at | paid_at | completed_at"
    )
    pdf.section_title("8.3. Таблица bot_settings")
    pdf.body_text("Key-value хранилище: commission_percent, min_amount, max_amount, currency.")
    pdf.section_title("8.4. Таблица operation_logs")
    pdf.body_text("Журнал: order_id, action, details, created_at.")

    # 9. Integrations
    pdf.add_page()
    pdf.chapter_title("9. Внешние интеграции")

    pdf.section_title("9.1. Telegram Bot API")
    pdf.body_text("Токен от @BotFather. Бот работает в режиме long polling (не webhook Telegram).")
    pdf.code_block("BOT_TOKEN=123456789:ABCdefGHI...")

    pdf.section_title("9.2. Platega.io")
    pdf.body_text("Платёжная система. Авторизация через заголовки X-MerchantId и X-Secret.")
    pdf.bullet("Создание платежа: POST https://app.platega.io/v2/transaction/process")
    pdf.bullet("Проверка статуса: GET https://app.platega.io/transaction/{id}")
    pdf.bullet("Callback: POST на ваш PUBLIC_WEBHOOK_URL (только HTTPS)")

    pdf.section_title("9.3. Steam API Provider")
    pdf.body_text("Внешний поставщик услуг пополнения Steam. Контракт в services/steam.py:")
    pdf.code_block(
        "POST /account/check  ->  {valid, login, region}\n"
        "POST /topup          ->  {order_id}\n"
        "GET  /topup/{id}     ->  статус пополнения"
    )

    # 10. Config
    pdf.add_page()
    pdf.chapter_title("10. Конфигурация (.env)")
    env_vars = [
        ("BOT_TOKEN", "Да", "Токен Telegram-бота"),
        ("ADMIN_IDS", "Да", "Telegram ID админов через запятую"),
        ("SUPPORT_USERNAME", "Нет", "Username поддержки без @"),
        ("PLATEGA_MERCHANT_ID", "Да", "UUID мерчанта Platega"),
        ("PLATEGA_SECRET", "Да", "API-ключ Platega"),
        ("PLATEGA_RETURN_URL", "Нет", "URL возврата после успешной оплаты"),
        ("PLATEGA_FAILED_URL", "Нет", "URL при неудачной оплате"),
        ("STEAM_API_URL", "Да*", "Base URL API провайдера Steam"),
        ("STEAM_API_KEY", "Да*", "Ключ API провайдера"),
        ("WEBHOOK_HOST", "Нет", "Хост webhook-сервера (0.0.0.0)"),
        ("WEBHOOK_PORT", "Нет", "Порт webhook (8080)"),
        ("WEBHOOK_PATH", "Нет", "Путь callback (/platega/callback)"),
        ("PUBLIC_WEBHOOK_URL", "Да", "Публичный HTTPS URL для Platega"),
        ("DATABASE_URL", "Нет", "Строка подключения SQLite/PostgreSQL"),
        ("DEFAULT_COMMISSION_PERCENT", "Нет", "Комиссия по умолчанию (5%)"),
        ("DEFAULT_MIN_AMOUNT", "Нет", "Мин. сумма (100)"),
        ("DEFAULT_MAX_AMOUNT", "Нет", "Макс. сумма (50000)"),
        ("LOG_LEVEL", "Нет", "Уровень логов (INFO)"),
    ]
    pdf.set_font("Arial", "B", 9)
    pdf.cell(52, 7, "Переменная", border=1)
    pdf.cell(16, 7, "Обяз.", border=1)
    pdf.cell(122, 7, "Описание", border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Arial", "", 9)
    for var, req, desc in env_vars:
        pdf.cell(52, 6, var[:24], border=1)
        pdf.cell(16, 6, req, border=1)
        pdf.cell(122, 6, desc[:70], border=1, new_x="LMARGIN", new_y="NEXT")

    # 11. Launch
    pdf.add_page()
    pdf.chapter_title("11. Запуск проекта")

    pdf.section_title("11.1. Локальный запуск (без Docker)")
    pdf.code_block(
        "cd steam_topup_bot\n"
        "python3 -m venv venv\n"
        "source venv/bin/activate        # Windows: venv\\Scripts\\activate\n"
        "pip install -r requirements.txt\n"
        "cp .env.example .env            # заполните ключи\n"
        "python run.py"
    )

    pdf.section_title("11.2. Запуск через Docker")
    pdf.code_block(
        "cp .env.example .env\n"
        "docker compose up -d --build\n"
        "docker compose logs -f bot\n"
        "curl http://localhost:8080/health"
    )

    pdf.section_title("11.3. Тест без токенов")
    pdf.code_block(
        "python dev_cli.py\n"
        "python dev_cli.py --auto-confirm\n"
        "python -m unittest tests.test_core -v"
    )

    pdf.section_title("11.4. Что происходит при запуске run.py")
    pdf.bullet("1. Загрузка настроек из .env")
    pdf.bullet("2. Создание/миграция таблиц БД (init_db)")
    pdf.bullet("3. Запуск Telegram-бота (polling)")
    pdf.bullet("4. Запуск webhook-сервера на порту 8080")
    pdf.bullet("5. Запуск фонового PaymentChecker")

    # 12. Deploy
    pdf.add_page()
    pdf.chapter_title("12. Развёртывание на сервере")
    pdf.section_title("12.1. Требования к серверу")
    pdf.bullet("VPS с Linux (Ubuntu 22.04+ рекомендуется)")
    pdf.bullet("Python 3.11+ или Docker")
    pdf.bullet("Домен с SSL-сертификатом (Let's Encrypt)")
    pdf.bullet("Открытый порт 443 (nginx) и 8080 (локально для прокси)")

    pdf.section_title("12.2. nginx + SSL")
    pdf.body_text(
        "Скопируйте deploy/nginx.conf.example, замените your-domain.com, "
        "получите сертификат certbot. Platega требует HTTPS для callback."
    )

    pdf.section_title("12.3. systemd автозапуск")
    pdf.body_text("Файл deploy/steam-topup-bot.service — пример unit для автозапуска при перезагрузке сервера.")

    pdf.section_title("12.4. Platega callback")
    pdf.body_text(
        "В личном кабинете Platega -> Настройки -> Callback URLs укажите:\n"
        "https://your-domain.com/platega/callback"
    )

    # 13. Testing
    pdf.add_page()
    pdf.chapter_title("13. Тестирование")
    pdf.section_title("13.1. dev_cli.py")
    pdf.body_text(
        "Интерактивный симулятор в терминале. Проходит полный цикл: логин -> сумма -> "
        "создание заказа -> симуляция оплаты -> пополнение Steam (mock). Не требует токенов."
    )
    pdf.section_title("13.2. Unit-тесты")
    pdf.body_text("tests/test_core.py — парсинг Steam-логинов, mock-платёжный flow.")
    pdf.section_title("13.3. Чеклист приёмки")
    pdf.body_text("docs/CHECKLIST.md — полный список пунктов для приёмки заказчиком.")

    # 14. Troubleshooting
    pdf.add_page()
    pdf.chapter_title("14. Устранение неполадок")
    issues = [
        ("Бот не отвечает", "Проверьте BOT_TOKEN. Смотрите logs/bot.log."),
        ("Оплата не подтверждается", "Проверьте callback URL в Platega и nginx SSL."),
        ("401 на webhook", "PLATEGA_MERCHANT_ID и PLATEGA_SECRET должны совпадать с ЛК Platega."),
        ("Пополнение не проходит", "Проверьте STEAM_API_URL и STEAM_API_KEY. Смотрите operation_logs."),
        ("ModuleNotFoundError", "Активируйте venv и выполните pip install -r requirements.txt."),
        ("БД заблокирована", "Не запускайте несколько инстансов на одном SQLite-файле."),
    ]
    for problem, solution in issues:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "B", 11)
        pdf.multi_cell(pdf.epw, 6, problem)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(pdf.epw, 6, solution)
        pdf.ln(2)

    pdf.ln(10)
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Arial", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.multi_cell(
        pdf.epw,
        6,
        "Документ сгенерирован автоматически из исходного кода проекта steam_topup_bot. "
        "Актуальные инструкции также доступны в README.md, DEPLOY.md и docs/HANDOVER.md.",
        align="C",
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUTPUT))
    print(f"PDF создан: {OUTPUT}")
    print(f"Размер: {OUTPUT.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    build_pdf()

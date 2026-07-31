# Steam Top-Up Bot

Telegram-бот для автоматического пополнения баланса Steam: приём платежей через [Platega.io](https://platega.io), зачисление средств через API-провайдера Steam, админ-панель прямо в Telegram.

## Возможности

### Для пользователя

- Запуск через `/start`, выбор языка (RU / EN)
- Ввод логина Steam или ссылки на профиль
- Определение региона аккаунта (при наличии Steam API)
- Ввод суммы, расчёт комиссии, подтверждение заказа
- Оплата через Platega.io
- Автоматическая проверка статуса оплаты (webhook + polling)
- Автопополнение Steam после успешной оплаты
- История операций и кнопка поддержки

### Для администратора (`/admin`)

- Просмотр заказов (все / успешные / неуспешные)
- Управление комиссией, минимальной и максимальной суммой
- Статистика: заказы, оборот, прибыль, новые пользователи
- Ручная отмена или завершение заказа
- Рассылка сообщений пользователям

### Техническое

- Защита от повторной обработки платежей (idempotency)
- Логирование операций (файл + база данных)
- Валидация входных данных
- Docker, systemd, пример конфигурации nginx

## Как это работает

```
Пользователь → Telegram Bot → Platega (оплата)
                    ↓
              Webhook / Polling
                    ↓
         OrderProcessor → Steam API (пополнение)
                    ↓
           Уведомление пользователю
```

## Требования

| Компонент | Описание |
|---|---|
| Python 3.11+ | или Docker + Docker Compose |
| Telegram Bot Token | [@BotFather](https://t.me/BotFather) |
| Platega.io | Merchant ID + Secret |
| Steam API | URL и ключ вашего провайдера пополнения |
| VPS с HTTPS | для webhook Platega |

## Быстрый старт

### Docker (рекомендуется)

```bash
git clone https://github.com/George0-00/steam_topup_bot.git
cd steam_topup_bot
cp .env.example .env   # заполните ключи
docker compose up -d --build
```

Проверка:

```bash
curl http://localhost:8080/health
# OK
```

### Без Docker

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env       # заполните ключи
python run.py
```

## Конфигурация

Скопируйте `.env.example` в `.env` и заполните переменные:

| Переменная | Назначение |
|---|---|
| `BOT_TOKEN` | Токен Telegram-бота |
| `ADMIN_IDS` | Telegram ID администраторов через запятую |
| `PLATEGA_MERCHANT_ID`, `PLATEGA_SECRET` | Ключи Platega.io |
| `STEAM_API_URL`, `STEAM_API_KEY` | API провайдера пополнения Steam |
| `PUBLIC_WEBHOOK_URL` | Публичный URL для callback Platega |
| `DEFAULT_COMMISSION_PERCENT` | Комиссия по умолчанию (%) |
| `DEFAULT_MIN_AMOUNT`, `DEFAULT_MAX_AMOUNT` | Лимиты суммы заказа |

Полный список переменных — в [.env.example](.env.example).

## Развёртывание в production

Подробная инструкция: [DEPLOY.md](DEPLOY.md) — Docker, VPS, nginx, SSL, systemd.

Краткий чеклист:

1. Заполнить `.env`
2. Запустить бота (`docker compose up -d` или `python run.py`)
3. Настроить nginx + SSL
4. Указать callback URL в личном кабинете Platega
5. Проверить `/start` и `/admin` в Telegram

## Тестирование без ключей

```bash
pip install -r requirements.txt
python dev_cli.py --auto-confirm
python -m unittest tests.test_core -v
```

## Структура проекта

```
steam_topup_bot/
├── bot/              # Telegram handlers, клавиатуры, локализация
├── config/           # Настройки из .env
├── db/               # Модели SQLAlchemy и репозиторий
├── services/         # Platega, Steam, обработка заказов
├── web/              # Webhook-сервер для Platega
├── locales/          # ru.json, en.json
├── deploy/           # nginx, systemd
├── tests/            # Unit-тесты
├── dev_cli.py        # Локальный симулятор без API
├── run.py            # Точка входа
├── Dockerfile
└── docker-compose.yml
```

## Документация

| Файл | Описание |
|---|---|
| [docs/HANDOVER.md](docs/HANDOVER.md) | Что входит в поставку, требования к запуску |
| [DEPLOY.md](DEPLOY.md) | Развёртывание Docker / VPS / nginx |
| [docs/CHECKLIST.md](docs/CHECKLIST.md) | Чеклист приёмочного тестирования |
| [.env.example](.env.example) | Шаблон конфигурации |

## Стек

Python 3.11+ · aiogram 3 · SQLAlchemy · aiohttp · Platega API · SQLite

## Лицензия

MIT — см. [LICENSE](LICENSE)

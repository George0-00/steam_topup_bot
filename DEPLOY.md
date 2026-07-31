# Руководство по развёртыванию

## Требования

- Python 3.11+ **или** Docker + Docker Compose
- Публичный сервер с HTTPS (для webhook Platega)
- Токен Telegram-бота ([@BotFather](https://t.me/BotFather))
- Аккаунт [Platega.io](https://platega.io) с API-ключами
- API провайдера пополнения Steam

---

## Вариант 1: Docker (рекомендуется)

```bash
cp .env.example .env
# заполните .env

docker compose up -d --build
docker compose logs -f bot
```

Проверка:

```bash
curl http://localhost:8080/health
# OK
```

Остановка:

```bash
docker compose down
```

Данные БД и логи хранятся в Docker volumes `bot_data` и `bot_logs`.

---

## Вариант 2: Без Docker (VPS / Linux)

```bash
sudo adduser steambot
sudo su - steambot

git clone <repo-url> steam_topup_bot   # или распакуйте архив
cd steam_topup_bot

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
nano .env   # заполните переменные

mkdir -p logs data
python run.py
```

### Автозапуск через systemd

```bash
sudo cp deploy/steam-topup-bot.service /etc/systemd/system/
# отредактируйте пути User/WorkingDirectory при необходимости

sudo systemctl daemon-reload
sudo systemctl enable steam-topup-bot
sudo systemctl start steam-topup-bot
sudo systemctl status steam-topup-bot
```

Логи:

```bash
journalctl -u steam-topup-bot -f
tail -f logs/bot.log
```

---

## HTTPS и webhook Platega

Platega отправляет callback только на **HTTPS** с валидным SSL.

1. Укажите домен на IP сервера (A-запись).
2. Установите nginx и certbot.
3. Скопируйте и адаптируйте `deploy/nginx.conf.example`.
4. В `.env` задайте:
   ```
   PUBLIC_WEBHOOK_URL=https://your-domain.com/platega/callback
   WEBHOOK_PATH=/platega/callback
   ```
5. В личном кабинете Platega → **Настройки → Callback URLs** укажите тот же URL.

Проверка доступности callback (с другого хоста):

```bash
curl -I https://your-domain.com/health
```

---

## Переменные окружения

| Переменная | Обязательно | Описание |
|---|---|---|
| `BOT_TOKEN` | да | Токен Telegram-бота |
| `ADMIN_IDS` | да | Telegram ID администраторов через запятую |
| `PLATEGA_MERCHANT_ID` | да | UUID мерчанта Platega |
| `PLATEGA_SECRET` | да | API-ключ Platega |
| `STEAM_API_URL` | да* | Base URL API провайдера Steam |
| `STEAM_API_KEY` | да* | Ключ API провайдера Steam |
| `PUBLIC_WEBHOOK_URL` | да | Публичный HTTPS URL callback |
| `SUPPORT_USERNAME` | нет | Username поддержки без @ |
| `DATABASE_URL` | нет | По умолчанию SQLite |

\* Без Steam API бот запустится, но пополнение баланса не выполнится.

---

## Подключение Steam API провайдера

Файл `services/steam.py` ожидает REST API:

```
POST {STEAM_API_URL}/account/check
Body: {"login": "steam_login"}
Response: {"valid": true, "login": "...", "region": "RU"}

POST {STEAM_API_URL}/topup
Body: {"login": "...", "amount": 500, "external_id": "123"}
Response: {"order_id": "..."}
```

Если API провайдера отличается — адаптируйте методы в `services/steam.py`.

---

## Обновление версии

```bash
docker compose down
git pull   # или замените файлы
docker compose up -d --build
```

При обновлении без Docker:

```bash
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart steam-topup-bot
```

---

## Резервное копирование

SQLite (Docker):

```bash
docker compose exec bot cat /app/data/steam_bot.db > backup_$(date +%Y%m%d).db
```

SQLite (без Docker):

```bash
cp steam_bot.db backup_$(date +%Y%m%d).db
```

---

## Устранение неполадок

| Проблема | Решение |
|---|---|
| Бот не отвечает | Проверьте `BOT_TOKEN`, логи `logs/bot.log` |
| Оплата не подтверждается | Проверьте callback URL в Platega и nginx |
| Пополнение не проходит | Проверьте `STEAM_API_URL` / `STEAM_API_KEY`, логи заказа в `/admin` |
| `401` на webhook | Совпадают ли `PLATEGA_MERCHANT_ID` и `PLATEGA_SECRET` |

Локальная проверка логики без ключей:

```bash
python dev_cli.py --auto-confirm
```

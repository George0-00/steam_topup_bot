"""
Локальный симулятор заказа без Telegram, Platega и Steam API.

Запуск:
    python dev_cli.py
    python dev_cli.py --auto-confirm   # сразу «оплачивает» заказ
"""

import argparse
import asyncio
import sys

from db.database import async_session, init_db
from db.models import OrderStatus
from db.repository import Repository
from services.mocks import MockPlategaService, MockSteamService
from services.order_processor import OrderProcessor
from services.settings_service import SettingsService


async def run(auto_confirm: bool) -> None:
    await init_db()
    platega = MockPlategaService()
    platega.auto_confirm = auto_confirm
    steam = MockSteamService()

    print("=== Steam Top-up Bot — dev simulator ===")
    print("Токены не нужны. Тестируется БД + бизнес-логика.\n")

    login = input("Steam login или URL: ").strip()
    account = await steam.resolve_account(login)
    if not account.valid:
        print(f"❌ Некорректный логин: {account.error}")
        return

    async with async_session() as session:
        repo = Repository(session)
        settings_svc = SettingsService(repo)
        currency = await settings_svc.get_currency()
        min_amount = await settings_svc.get_min_amount()
        max_amount = await settings_svc.get_max_amount()

        print(f"✅ Аккаунт: {account.login}, регион: {account.region or 'не определён'}")
        print(f"   Лимиты: {min_amount}–{max_amount} {currency}")

        raw_amount = input(f"Сумма пополнения ({currency}): ").strip().replace(",", ".")
        try:
            amount = float(raw_amount)
        except ValueError:
            print("❌ Введите число")
            return

        error = await settings_svc.validate_amount(amount)
        if error:
            print(f"❌ Сумма вне лимитов: {error}")
            return

        commission, total = await settings_svc.calculate_total(amount)
        print(f"\n📋 Итого: {amount} + комиссия {commission} = {total} {currency}")

        if input("Создать заказ? [y/N]: ").strip().lower() not in {"y", "yes", "д", "да"}:
            print("Отменено.")
            return

        user = await repo.get_or_create_user(telegram_id=999001, username="dev_user")
        order = await repo.create_order(
            user_id=user.id,
            steam_login=account.login,
            steam_region=account.region,
            amount=amount,
            commission=commission,
            total_amount=total,
            currency=currency,
        )
        await repo.log_operation("dev_order_created", None, order.id)

        payment = await platega.create_payment(
            amount=total,
            currency=currency,
            description=f"Dev order #{order.id}",
            payload=str(order.id),
            return_url="https://example.test/ok",
            failed_url="https://example.test/fail",
            user_id="999001",
            user_name="dev_user",
        )
        await repo.update_order_payment(order.id, payment.transaction_id, payment.url)
        await session.commit()

        print(f"\n✅ Заказ #{order.id} создан")
        print(f"   Payment ID: {payment.transaction_id}")
        print(f"   Mock URL:   {payment.url}")
        print(f"   Статус:     {payment.status}")

        processor = OrderProcessor(repo, steam, platega, bot=None)

        if auto_confirm:
            print("\n⏳ auto-confirm: помечаем оплату как CONFIRMED...")
            await processor.handle_payment_confirmed(order.id, payment.transaction_id)
        else:
            action = input("\nСимулировать оплату? [confirm/cancel/skip]: ").strip().lower()
            if action in {"confirm", "c", "y", "yes", "да"}:
                platega.set_status(payment.transaction_id, platega.CONFIRMED)
                await processor.handle_payment_confirmed(order.id, payment.transaction_id)
            elif action in {"cancel", "n", "no", "нет"}:
                platega.set_status(payment.transaction_id, platega.CANCELED)
                await processor.handle_payment_cancelled(order.id, "dev_cancel")
            else:
                print("Оплата пропущена — заказ остаётся pending_payment.")
                return

        order = await repo.get_order(order.id)
        print(f"\n📦 Финальный статус заказа #{order.id}: {order.status}")
        if order.steam_order_id:
            print(f"   Steam order: {order.steam_order_id}")
        if steam.topups:
            print(f"   Mock topups: {steam.topups}")

        if order.status == OrderStatus.COMPLETED.value:
            print("\n🎉 Полный цикл пройден успешно (без реальных токенов).")
        elif order.status == OrderStatus.CANCELLED.value:
            print("\n🚫 Заказ отменён (как и ожидалось).")
        else:
            print(f"\n⚠️  Неожиданный статус: {order.status}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Dev simulator without API tokens")
    parser.add_argument("--auto-confirm", action="store_true", help="Auto-confirm payment")
    args = parser.parse_args()
    try:
        asyncio.run(run(args.auto_confirm))
    except KeyboardInterrupt:
        print("\nВыход.")
        sys.exit(0)


if __name__ == "__main__":
    main()

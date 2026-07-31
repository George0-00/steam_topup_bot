from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    steam_login = State()
    amount = State()
    confirm = State()


class AdminStates(StatesGroup):
    set_commission = State()
    set_min_amount = State()
    set_max_amount = State()
    broadcast = State()

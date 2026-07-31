from aiogram.filters import BaseFilter
from aiogram.types import Message

from config.settings import get_settings


class IsAdminFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        return message.from_user.id in get_settings().admin_id_list

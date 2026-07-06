from aiogram.filters import BaseFilter

from config import ADMIN_IDS


class IsAdmin(BaseFilter):
    """Подходит и для Message, и для CallbackQuery — у обоих есть from_user."""

    async def __call__(self, event) -> bool:
        user = event.from_user
        return user is not None and user.id in ADMIN_IDS

from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from config import MASTERS, SERVICES, get_master, ADMIN_IDS
from utils.slots import format_date_human


def contact_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📱 Отправить номер телефона", request_contact=True)
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)


def main_menu_keyboard(user_id: int | None = None) -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📅 Записаться")
    builder.button(text="🗓 Мои записи")
    builder.button(text="ℹ️ О салоне")
    builder.button(text="📞 Контакты")
    if user_id and user_id in ADMIN_IDS:
        builder.button(text="⚙️ Админ-панель")
        builder.adjust(2, 2, 1)
    else:
        builder.adjust(2, 2)
    return builder.as_markup(resize_keyboard=True)


def masters_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for m in MASTERS:
        builder.button(text=f"💇 {m.name} — {m.specialization}", callback_data=f"master:{m.id}")
    builder.button(text="✖️ Отмена", callback_data="cancel_flow")
    builder.adjust(1)
    return builder.as_markup()


def services_keyboard(master_id: int) -> InlineKeyboardMarkup:
    master = get_master(master_id)
    builder = InlineKeyboardBuilder()
    for service_id in master.services:
        service = next(s for s in SERVICES if s.id == service_id)
        builder.button(
            text=f"{service.name} — {service.duration_min} мин, {service.price} грн",
            callback_data=f"service:{service.id}",
        )
    builder.button(text="⬅️ Назад к мастерам", callback_data="back:masters")
    builder.button(text="✖️ Отмена", callback_data="cancel_flow")
    builder.adjust(1)
    return builder.as_markup()


def dates_keyboard(dates: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for d in dates:
        builder.button(text=format_date_human(d), callback_data=f"date:{d.strftime('%Y%m%d')}")
    builder.button(text="⬅️ Назад к услугам", callback_data="back:services")
    builder.button(text="✖️ Отмена", callback_data="cancel_flow")
    builder.adjust(2)
    return builder.as_markup()


def times_keyboard(slots: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for t in slots:
        builder.button(text=t, callback_data=f"time:{t.replace(':', '')}")
    builder.button(text="⬅️ Назад к датам", callback_data="back:dates")
    builder.button(text="✖️ Отмена", callback_data="cancel_flow")
    builder.adjust(3)
    return builder.as_markup()


def confirm_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить запись", callback_data="confirm_booking")
    builder.button(text="✖️ Отмена", callback_data="cancel_flow")
    builder.adjust(1)
    return builder.as_markup()


def my_bookings_keyboard(bookings) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for b in bookings:
        builder.button(text=f"❌ Отменить запись №{b.id}", callback_data=f"cancel_booking:{b.id}")
    builder.adjust(1)
    return builder.as_markup()

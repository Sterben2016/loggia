from datetime import datetime, timedelta

from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from config import MASTERS, BOOKING_DAYS_AHEAD, get_master
from utils.slots import format_date_human


def admin_menu_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📋 Записи на сегодня")
    builder.button(text="📆 Все активные записи")
    builder.button(text="🚫 Управление расписанием")
    builder.button(text="📊 Статистика")
    builder.button(text="🔙 В главное меню")
    builder.adjust(2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def admin_bookings_keyboard(bookings) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for b in bookings:
        builder.button(text=f"❌ №{b.id} — отменить", callback_data=f"admin_cancel:{b.id}")
    builder.adjust(1)
    return builder.as_markup()


def admin_masters_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for m in MASTERS:
        builder.button(text=m.name, callback_data=f"admin_schedule_master:{m.id}")
    builder.adjust(1)
    return builder.as_markup()


async def admin_schedule_dates_keyboard(master_id: int, days_off_dates: set) -> InlineKeyboardMarkup:
    master = get_master(master_id)
    builder = InlineKeyboardBuilder()
    today = datetime.now().date()
    for i in range(BOOKING_DAYS_AHEAD):
        d = today + timedelta(days=i)
        if d.weekday() not in master.work_days:
            continue
        mark = "🚫" if d in days_off_dates else "✅"
        builder.button(
            text=f"{mark} {format_date_human(d)}",
            callback_data=f"toggle_dayoff:{master_id}:{d.strftime('%Y%m%d')}",
        )
    builder.button(text="⬅️ Назад", callback_data="admin_schedule_back")
    builder.adjust(2)
    return builder.as_markup()

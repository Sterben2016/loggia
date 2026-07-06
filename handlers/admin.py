from datetime import datetime

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from config import get_master, get_service
from database.requests import (
    get_bookings_for_date, get_all_active_bookings, count_stats,
    get_days_off_for_master, toggle_day_off, cancel_booking, get_booking_by_id,
)
from keyboards.admin_kb import (
    admin_menu_keyboard, admin_bookings_keyboard, admin_masters_keyboard,
    admin_schedule_dates_keyboard,
)
from utils.filters import IsAdmin
from utils.slots import format_date_human

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == "⚙️ Админ-панель")
async def admin_panel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("🛠 Админ-панель Loggia:", reply_markup=admin_menu_keyboard())


@router.message(F.text == "📋 Записи на сегодня")
async def today_bookings(message: Message):
    today = datetime.now().date()
    bookings = await get_bookings_for_date(today)
    if not bookings:
        await message.answer("На сегодня записей нет.")
        return

    text = f"📋 <b>Записи на {format_date_human(today)}:</b>\n\n"
    for b in bookings:
        master = get_master(b.master_id)
        service = get_service(b.service_id)
        text += (
            f"№{b.id} — {b.time}\n"
            f"   {master.name} — {service.name}\n"
            f"   👤 {b.client_name}, 📞 {b.client_phone}\n\n"
        )
    await message.answer(text, reply_markup=admin_bookings_keyboard(bookings))


@router.message(F.text == "📆 Все активные записи")
async def all_bookings(message: Message):
    bookings = await get_all_active_bookings()
    if not bookings:
        await message.answer("Активных записей нет.")
        return

    chunks = []
    text = "📆 <b>Все активные записи:</b>\n\n"
    for b in bookings:
        master = get_master(b.master_id)
        service = get_service(b.service_id)
        text += (
            f"№{b.id} — {format_date_human(b.date)} в {b.time}\n"
            f"   {master.name} — {service.name}\n"
            f"   👤 {b.client_name}, 📞 {b.client_phone}\n\n"
        )
        if len(text) > 3500:
            chunks.append(text)
            text = ""
    if text:
        chunks.append(text)

    for i, chunk in enumerate(chunks):
        if i == len(chunks) - 1:
            await message.answer(chunk, reply_markup=admin_bookings_keyboard(bookings))
        else:
            await message.answer(chunk)


@router.message(F.text == "📊 Статистика")
async def stats(message: Message):
    data = await count_stats()
    await message.answer(
        "📊 <b>Статистика Loggia:</b>\n\n"
        f"👥 Зарегистрировано клиентов: {data['total_users']}\n"
        f"🗓 Всего записей: {data['total_bookings']}\n"
        f"✅ Активных записей: {data['active_bookings']}"
    )


@router.message(F.text == "🚫 Управление расписанием")
async def schedule_management(message: Message):
    await message.answer("Выберите мастера для управления расписанием:", reply_markup=admin_masters_keyboard())


@router.callback_query(F.data.startswith("admin_schedule_master:"))
async def schedule_master(callback: CallbackQuery):
    master_id = int(callback.data.split(":")[1])
    master = get_master(master_id)
    days_off = await get_days_off_for_master(master_id)
    kb = await admin_schedule_dates_keyboard(master_id, days_off)
    await callback.message.edit_text(
        f"Расписание мастера <b>{master.name}</b>.\n"
        "✅ — рабочий день, 🚫 — выходной.\nНажмите на дату, чтобы переключить статус:",
        reply_markup=kb,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("toggle_dayoff:"))
async def toggle_dayoff_handler(callback: CallbackQuery):
    _, master_id_str, date_str = callback.data.split(":")
    master_id = int(master_id_str)
    target_date = datetime.strptime(date_str, "%Y%m%d").date()

    is_now_off = await toggle_day_off(master_id, target_date)
    days_off = await get_days_off_for_master(master_id)
    kb = await admin_schedule_dates_keyboard(master_id, days_off)
    master = get_master(master_id)

    status_text = "стал выходным 🚫" if is_now_off else "снова рабочий ✅"
    await callback.message.edit_text(
        f"Расписание мастера <b>{master.name}</b>.\n"
        f"{format_date_human(target_date)} {status_text}\n\n"
        "✅ — рабочий день, 🚫 — выходной.\nНажмите на дату, чтобы переключить статус:",
        reply_markup=kb,
    )
    await callback.answer()


@router.callback_query(F.data == "admin_schedule_back")
async def admin_schedule_back(callback: CallbackQuery):
    await callback.message.edit_text(
        "Выберите мастера для управления расписанием:",
        reply_markup=admin_masters_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_cancel:"))
async def admin_cancel_booking(callback: CallbackQuery):
    booking_id = int(callback.data.split(":")[1])
    booking = await get_booking_by_id(booking_id)
    if booking is None:
        await callback.answer("Запись не найдена.", show_alert=True)
        return

    await cancel_booking(booking_id)
    await callback.answer("Запись отменена ✅")

    master = get_master(booking.master_id)
    service = get_service(booking.service_id)
    try:
        await callback.bot.send_message(
            booking.telegram_id,
            f"⚠️ Ваша запись №{booking_id} была отменена администратором.\n"
            f"{master.name} — {service.name}, "
            f"{format_date_human(booking.date)} в {booking.time}\n\n"
            "Свяжитесь с нами для уточнения деталей.",
        )
    except Exception:
        pass

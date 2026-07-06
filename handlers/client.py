from datetime import datetime

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from config import get_master, get_service, ADMIN_IDS
from database.requests import (
    create_user, get_user, get_user_active_bookings, create_booking,
    cancel_booking, get_booking_by_id,
)
from keyboards.client_kb import (
    contact_keyboard, main_menu_keyboard, masters_keyboard, services_keyboard,
    dates_keyboard, times_keyboard, confirm_keyboard, my_bookings_keyboard,
)
from states.states import Registration, Booking
from utils.slots import get_available_dates, get_free_slots, format_date_human

router = Router()


# =================== Регистрация ===================

@router.message(Registration.waiting_name)
async def process_name(message: Message, state: FSMContext):
    name = (message.text or "").strip()
    if len(name) < 2:
        await message.answer("Пожалуйста, введите корректное имя (минимум 2 символа).")
        return
    await state.update_data(full_name=name)
    await message.answer(
        f"Приятно познакомиться, {name}! 😊\n"
        "Теперь поделитесь номером телефона, нажав на кнопку ниже:",
        reply_markup=contact_keyboard(),
    )
    await state.set_state(Registration.waiting_phone)


@router.message(Registration.waiting_phone, F.contact)
async def process_phone_contact(message: Message, state: FSMContext):
    phone = message.contact.phone_number
    data = await state.get_data()
    full_name = data.get("full_name")
    await create_user(message.from_user.id, full_name, phone)
    await state.clear()
    await message.answer(
        "✅ Регистрация завершена!\nТеперь вы можете записаться к мастеру.",
        reply_markup=main_menu_keyboard(message.from_user.id),
    )


@router.message(Registration.waiting_phone, F.text)
async def process_phone_text(message: Message, state: FSMContext):
    phone = message.text.strip()
    if len(phone) < 6:
        await message.answer("Пожалуйста, отправьте номер телефона кнопкой ниже или введите его текстом.")
        return
    data = await state.get_data()
    full_name = data.get("full_name")
    await create_user(message.from_user.id, full_name, phone)
    await state.clear()
    await message.answer(
        "✅ Регистрация завершена!\nТеперь вы можете записаться к мастеру.",
        reply_markup=main_menu_keyboard(message.from_user.id),
    )


# =================== Запись: старт ===================

@router.message(F.text == "📅 Записаться")
async def start_booking(message: Message, state: FSMContext):
    user = await get_user(message.from_user.id)
    if user is None:
        await message.answer("Сначала нужно зарегистрироваться. Введите /start")
        return
    await state.clear()
    await state.set_state(Booking.choosing_master)
    await message.answer("Выберите мастера:", reply_markup=masters_keyboard())


@router.callback_query(F.data == "cancel_flow")
async def cancel_flow(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Запись отменена.")
    await callback.message.answer("Главное меню:", reply_markup=main_menu_keyboard(callback.from_user.id))
    await callback.answer()


@router.callback_query(F.data == "back:masters")
async def back_to_masters(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Booking.choosing_master)
    await callback.message.edit_text("Выберите мастера:", reply_markup=masters_keyboard())
    await callback.answer()


@router.callback_query(Booking.choosing_master, F.data.startswith("master:"))
async def choose_master(callback: CallbackQuery, state: FSMContext):
    master_id = int(callback.data.split(":")[1])
    master = get_master(master_id)
    await state.update_data(master_id=master_id)
    await state.set_state(Booking.choosing_service)
    await callback.message.edit_text(
        f"Мастер: <b>{master.name}</b> ({master.specialization})\n\nВыберите услугу:",
        reply_markup=services_keyboard(master_id),
    )
    await callback.answer()


@router.callback_query(F.data == "back:services")
async def back_to_services(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    master_id = data.get("master_id")
    await state.set_state(Booking.choosing_service)
    await callback.message.edit_text("Выберите услугу:", reply_markup=services_keyboard(master_id))
    await callback.answer()


@router.callback_query(Booking.choosing_service, F.data.startswith("service:"))
async def choose_service(callback: CallbackQuery, state: FSMContext):
    service_id = int(callback.data.split(":")[1])
    service = get_service(service_id)
    data = await state.get_data()
    master_id = data.get("master_id")

    await state.update_data(service_id=service_id)

    dates = await get_available_dates(master_id)
    if not dates:
        await callback.message.edit_text(
            "К сожалению, у этого мастера нет свободных дней в ближайшее время. "
            "Попробуйте выбрать другого мастера.",
            reply_markup=services_keyboard(master_id),
        )
        await callback.answer()
        return

    await state.set_state(Booking.choosing_date)
    await callback.message.edit_text(
        f"Услуга: <b>{service.name}</b> ({service.duration_min} мин, {service.price} грн)\n\n"
        "Выберите дату:",
        reply_markup=dates_keyboard(dates),
    )
    await callback.answer()


@router.callback_query(F.data == "back:dates")
async def back_to_dates(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    master_id = data.get("master_id")
    dates = await get_available_dates(master_id)
    await state.set_state(Booking.choosing_date)
    await callback.message.edit_text("Выберите дату:", reply_markup=dates_keyboard(dates))
    await callback.answer()


@router.callback_query(Booking.choosing_date, F.data.startswith("date:"))
async def choose_date(callback: CallbackQuery, state: FSMContext):
    date_str = callback.data.split(":")[1]
    target_date = datetime.strptime(date_str, "%Y%m%d").date()
    data = await state.get_data()
    master_id = data.get("master_id")
    service_id = data.get("service_id")
    service = get_service(service_id)

    slots = await get_free_slots(master_id, service, target_date)
    await state.update_data(date=date_str)

    if not slots:
        dates = await get_available_dates(master_id)
        await callback.message.edit_text(
            "На эту дату свободного времени не осталось 😔\nВыберите другую дату:",
            reply_markup=dates_keyboard(dates),
        )
        await callback.answer()
        return

    await state.set_state(Booking.choosing_time)
    await callback.message.edit_text(
        f"Дата: <b>{format_date_human(target_date)}</b>\n\nВыберите время:",
        reply_markup=times_keyboard(slots),
    )
    await callback.answer()


@router.callback_query(Booking.choosing_time, F.data.startswith("time:"))
async def choose_time(callback: CallbackQuery, state: FSMContext):
    time_raw = callback.data.split(":")[1]
    time_str = f"{time_raw[:2]}:{time_raw[2:]}"
    data = await state.get_data()
    master = get_master(data["master_id"])
    service = get_service(data["service_id"])
    target_date = datetime.strptime(data["date"], "%Y%m%d").date()

    await state.update_data(time=time_str)
    await state.set_state(Booking.confirming)

    await callback.message.edit_text(
        "📋 <b>Проверьте данные записи:</b>\n\n"
        f"💇 Мастер: {master.name}\n"
        f"✂️ Услуга: {service.name}\n"
        f"⏱ Длительность: {service.duration_min} мин\n"
        f"💰 Цена: {service.price} грн\n"
        f"📅 Дата: {format_date_human(target_date)}\n"
        f"🕒 Время: {time_str}\n\n"
        "Всё верно?",
        reply_markup=confirm_keyboard(),
    )
    await callback.answer()


@router.callback_query(Booking.confirming, F.data == "confirm_booking")
async def confirm_booking(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    master = get_master(data["master_id"])
    service = get_service(data["service_id"])
    target_date = datetime.strptime(data["date"], "%Y%m%d").date()
    time_str = data["time"]

    user = await get_user(callback.from_user.id)

    booking = await create_booking(
        telegram_id=callback.from_user.id,
        client_name=user.full_name,
        client_phone=user.phone,
        master_id=master.id,
        service_id=service.id,
        target_date=target_date,
        time_str=time_str,
    )

    await state.clear()
    await callback.message.edit_text(
        f"🎉 Запись №{booking.id} успешно создана!\n\n"
        f"💇 {master.name} — {service.name}\n"
        f"📅 {format_date_human(target_date)} в {time_str}\n\n"
        "Ждём вас в назначенное время! Если планы изменятся — "
        "отменить запись можно в разделе «Мои записи»."
    )
    await callback.message.answer("Главное меню:", reply_markup=main_menu_keyboard(callback.from_user.id))

    for admin_id in ADMIN_IDS:
        try:
            await callback.bot.send_message(
                admin_id,
                "🆕 <b>Новая запись!</b>\n\n"
                f"👤 Клиент: {user.full_name} ({user.phone})\n"
                f"💇 Мастер: {master.name}\n"
                f"✂️ Услуга: {service.name}\n"
                f"📅 {format_date_human(target_date)} в {time_str}",
            )
        except Exception:
            pass

    await callback.answer()


# =================== Мои записи ===================

@router.message(F.text == "🗓 Мои записи")
async def my_bookings(message: Message, state: FSMContext):
    await state.clear()
    bookings = await get_user_active_bookings(message.from_user.id)
    if not bookings:
        await message.answer("У вас пока нет активных записей.")
        return

    text = "🗓 <b>Ваши активные записи:</b>\n\n"
    for b in bookings:
        master = get_master(b.master_id)
        service = get_service(b.service_id)
        text += (
            f"№{b.id} — {format_date_human(b.date)} в {b.time}\n"
            f"   {master.name}, {service.name}\n\n"
        )

    await message.answer(text, reply_markup=my_bookings_keyboard(bookings))


@router.callback_query(F.data.startswith("cancel_booking:"))
async def cancel_own_booking(callback: CallbackQuery):
    booking_id = int(callback.data.split(":")[1])
    booking = await get_booking_by_id(booking_id)

    if booking is None or booking.telegram_id != callback.from_user.id:
        await callback.answer("Запись не найдена.", show_alert=True)
        return

    await cancel_booking(booking_id)
    await callback.message.edit_text(f"❌ Запись №{booking_id} отменена.")
    await callback.answer("Запись отменена")

    master = get_master(booking.master_id)
    service = get_service(booking.service_id)
    for admin_id in ADMIN_IDS:
        try:
            await callback.bot.send_message(
                admin_id,
                f"⚠️ Клиент отменил запись №{booking_id}\n"
                f"{master.name} — {service.name}, "
                f"{format_date_human(booking.date)} в {booking.time}",
            )
        except Exception:
            pass

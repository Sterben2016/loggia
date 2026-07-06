from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from config import SALON_NAME, SALON_ADDRESS, SALON_PHONE, SALON_WORK_HOURS
from database.requests import get_user
from keyboards.client_kb import main_menu_keyboard
from states.states import Registration

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user = await get_user(message.from_user.id)

    if user is None:
        await message.answer(
            f"👋 Добро пожаловать в <b>{SALON_NAME}</b>!\n\n"
            "Прежде чем записаться, давайте познакомимся.\n"
            "Напишите, пожалуйста, ваше имя:"
        )
        await state.set_state(Registration.waiting_name)
        return

    await message.answer(
        f"С возвращением, {user.full_name}! 🌸\nВыберите действие в меню ниже.",
        reply_markup=main_menu_keyboard(message.from_user.id),
    )


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Главное меню:", reply_markup=main_menu_keyboard(message.from_user.id))


@router.message(F.text == "🔙 В главное меню")
async def back_to_main(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Главное меню:", reply_markup=main_menu_keyboard(message.from_user.id))


@router.message(F.text == "ℹ️ О салоне")
async def about_salon(message: Message):
    await message.answer(
        f"💅 <b>{SALON_NAME}</b> — салон красоты.\n\n"
        f"📍 Адрес: {SALON_ADDRESS}\n"
        f"🕒 Часы работы: {SALON_WORK_HOURS}\n\n"
        "Мы будем рады видеть вас!"
    )


@router.message(F.text == "📞 Контакты")
async def contacts(message: Message):
    await message.answer(f"📞 Телефон: {SALON_PHONE}\n📍 Адрес: {SALON_ADDRESS}")

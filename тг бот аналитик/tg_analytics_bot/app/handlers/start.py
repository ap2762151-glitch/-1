from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

start_router = Router()


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="/analyze"), KeyboardButton(text="/buy")],
            [KeyboardButton(text="/balance"), KeyboardButton(text="/help")],
        ],
        resize_keyboard=True,
    )


@start_router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    text = (
        "👋 Привет! Я бот аналитики Telegram-каналов.\n\n"
        "Доступные команды:\n"
        "/analyze — анализ канала\n"
        "/buy — покупка отчетов\n"
        "/balance — баланс отчетов\n"
        "/help — справка по командам"
    )
    await message.answer(text, reply_markup=main_menu_keyboard())


@start_router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    text = (
        "ℹ️ Справка по командам:\n\n"
        "/start — приветствие и меню\n"
        "/analyze — пришлите @username или ссылку t.me/ для краткого отчета\n"
        "/buy — покупка 1/5/10 отчетов (или ссылки на оплату)\n"
        "/balance — показывает, сколько отчетов осталось\n"
        "/help — эта справка\n\n"
        "После /analyze можно нажать «Скачать PDF (спишется 1 отчет)» для полного отчета."
    )
    await message.answer(text)

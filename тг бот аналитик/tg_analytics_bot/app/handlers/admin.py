from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, desc
from datetime import datetime, timedelta

from ..config import settings
from ..models import get_async_session
from ..models.user import User
from ..services.user_service import get_or_create_user, add_balance


admin_router = Router()


def admin_keyboard() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="👥 Пользователи", callback_data="admin:users")
    kb.button(text="💳 Платежи", callback_data="buy:menu")
    kb.button(text="➕ Выдать 1 отчёт (тест)", callback_data="grant:test1")
    kb.button(text="🎁 Выдать по @username", callback_data="admin:grant")
    kb.adjust(1)
    return kb


@admin_router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if message.from_user.id not in settings.admin_ids:
        return
    await message.answer("Панель администратора", reply_markup=admin_keyboard().as_markup())


@admin_router.callback_query(F.data == "admin:users")
async def on_admin_users(callback: CallbackQuery) -> None:
    if not callback.message:
        return
    if callback.from_user.id not in settings.admin_ids:
        await callback.answer()
        return

    async for session in get_async_session():
        res = await session.execute(
            select(User).order_by(desc(User.created_at)).limit(50)
        )
        users = res.scalars().all()

    if not users:
        await callback.message.answer("Пользователей пока нет.")
        await callback.answer()
        return

    # Простое смещение времени без zoneinfo (для Windows)
    moscow_offset = timedelta(hours=3)  # UTC+3
    lines: list[str] = ["Последние пользователи (до 50) — время: MSK:"]
    for u in users:
        uname = f"@{u.username}" if u.username else str(u.telegram_id)
        created_utc = u.created_at
        if created_utc:
            # Предполагаем, что created_at в UTC, добавляем +3 часа для Москвы
            moscow_time = created_utc + moscow_offset
            ts = moscow_time.strftime("%Y-%m-%d %H:%M")
        else:
            ts = "-"
        lines.append(f"• {uname} | balance={int(u.balance or 0)} | {ts}")

    await callback.message.answer("\n".join(lines))
    await callback.answer()


class AdminStates(StatesGroup):
    grant_waiting = State()


@admin_router.callback_query(F.data == "admin:grant")
async def on_admin_grant(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        return
    if callback.from_user.id not in settings.admin_ids:
        await callback.answer()
        return
    await state.set_state(AdminStates.grant_waiting)
    await callback.message.answer(
        "Отправьте строку в формате: @username количество\nНапример: @someuser 3"
    )
    await callback.answer()


@admin_router.message(AdminStates.grant_waiting)
async def on_admin_grant_input(message: Message, state: FSMContext) -> None:
    if message.from_user.id not in settings.admin_ids:
        return
    text = (message.text or "").strip()
    parts = text.split()
    if len(parts) < 2:
        await message.answer("Нужно указать @username и количество. Пример: @someuser 2")
        return
    username_raw, amount_raw = parts[0], parts[1]
    if not username_raw.startswith("@"):
        await message.answer("Укажите юзернейм с @. Пример: @someuser 2")
        return
    try:
        amount = int(amount_raw)
        if amount <= 0:
            raise ValueError
    except Exception:
        await message.answer("Количество должно быть положительным числом")
        return

    username = username_raw[1:]
    async for session in get_async_session():
        res = await session.execute(select(User).where(User.username == username))
        u = res.scalar_one_or_none()
        if not u:
            await message.answer("Пользователь с таким @username не найден. Он должен сначала написать боту (/start).")
            await state.clear()
            return
        # Grant balance
        await add_balance(session, u, amount)
        await session.commit()

    await message.answer(f"Начислено {amount} отчёт(а/ов) для @{username}.")
    await state.clear()


@admin_router.callback_query(F.data == "grant:test1")
async def on_grant_test_one(callback: CallbackQuery) -> None:
    if not callback.message:
        return
    if callback.from_user.id not in settings.admin_ids:
        await callback.answer()
        return
    async for session in get_async_session():
        user = await get_or_create_user(session, callback.from_user.id, callback.from_user.username)
        await add_balance(session, user, 1)
        await session.commit()
    await callback.message.answer("Тест: начислен 1 отчет ✅. Можете запустить /analyze.")
    await callback.answer()



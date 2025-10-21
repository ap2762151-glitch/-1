from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.types.input_file import BufferedInputFile, FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, desc
from datetime import datetime

from ..models import get_async_session
from ..models.payment import Payment
from ..models.user_flag import UserFlag
from ..services.payment_service import PRICING, create_payment_link, check_payment
from ..services.user_service import get_or_create_user, add_balance, add_spent, spend_balance
from ..services.cache_service import analysis_cache
from ..services.pdf_report import generate_pdf_report
from ..services.telegram_parser import get_channel_info
from ..config import settings
from ..models.user import User


payment_router = Router()


@payment_router.message(Command("payments"))
async def cmd_payments(message: Message) -> None:
    if message.from_user.id not in settings.admin_ids:
        return
    async for session in get_async_session():
        res = await session.execute(
            select(Payment).order_by(desc(Payment.created_at)).limit(20)
        )
        items = res.scalars().all()
    if not items:
        await message.answer("Платежей пока нет.")
        return
    lines = ["Последние платежи:"]
    for p in items:
        lines.append(
            f"#{p.id} | {p.status} | {p.product_code} | {p.amount} {p.currency} | user_id={p.user_id} | {p.created_at:%Y-%m-%d %H:%M}"
        )
    await message.answer("\n".join(lines))


@payment_router.message(Command("grant"))
async def cmd_grant(message: Message) -> None:
    if message.from_user.id not in settings.admin_ids:
        return
    parts = (message.text or "").strip().split()
    if len(parts) < 3:
        await message.answer("Использование: /grant @username|telegram_id <количество>")
        return
    target = parts[1]
    try:
        credits = int(parts[2])
        if credits <= 0:
            raise ValueError
    except Exception:
        await message.answer("Количество должно быть положительным числом")
        return

    username = None
    telegram_id = None
    if target.startswith("@"):
        username = target[1:]
    else:
        try:
            telegram_id = int(target)
        except Exception:
            await message.answer("Укажите @username или числовой telegram_id")
            return

    async for session in get_async_session():
        if username:
            res = await session.execute(select(User).where(User.username == username))
        else:
            res = await session.execute(select(User).where(or_(User.telegram_id == telegram_id, User.id == telegram_id)))
        user = res.scalar_one_or_none()
        if not user:
            await message.answer("Пользователь не найден в базе. Он должен сначала написать боту (/start).")
            return
        await add_balance(session, user, credits)
        await session.commit()
        await message.answer(f"Начислено {credits} отчет(а/ов) пользователю @{user.username or user.telegram_id}.")


@payment_router.message(Command("balance"))
async def cmd_balance(message: Message) -> None:
    async for session in get_async_session():
        user = await get_or_create_user(session, message.from_user.id, message.from_user.username)
        await session.commit()
        bal = int(user.balance or 0)
    await message.answer(f"Ваш баланс: {bal} отчет(а/ов)")


def pricing_keyboard_links() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    if settings.payment_link_single:
        kb.button(text="Купить 1 отчет (99 руб)", url=settings.payment_link_single)
    if settings.payment_link_pack5:
        kb.button(text="Пакет 5 отчетов (399 руб)", url=settings.payment_link_pack5)
    if settings.payment_link_pack10:
        kb.button(text="Пакет 10 отчетов (699 руб)", url=settings.payment_link_pack10)
    kb.button(text="Пробный краткий отчёт", callback_data="trial:start")
    kb.adjust(1)
    return kb


def pricing_keyboard() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="Купить 1 отчет (99 руб)", callback_data="buy:single_report")
    kb.button(text="Пакет 5 отчетов (399 руб)", callback_data="buy:pack_5")
    kb.button(text="Пакет 10 отчетов (699 руб)", callback_data="buy:pack_10")
    kb.button(text="Пробный краткий отчёт", callback_data="trial:start")
    kb.adjust(1)
    return kb


@payment_router.message(Command("buy"))
async def cmd_buy(message: Message) -> None:
    if settings.payment_mode == "links":
        await message.answer("Выберите пакет и оплатите по ссылке. Отчеты зачислятся автоматически после оплаты.", reply_markup=pricing_keyboard_links().as_markup())
    else:
        await message.answer("Выберите пакет отчетов:", reply_markup=pricing_keyboard().as_markup())


@payment_router.callback_query(F.data == "buy:menu")
async def on_buy_menu(callback: CallbackQuery) -> None:
    if not callback.message:
        return
    if settings.payment_mode == "links":
        await callback.message.answer("Выберите пакет и оплатите по ссылке. Отчеты зачислятся автоматически после оплаты.", reply_markup=pricing_keyboard_links().as_markup())
    else:
        await callback.message.answer("Выберите пакет отчетов:", reply_markup=pricing_keyboard().as_markup())
    await callback.answer()




class TrialStates(StatesGroup):
    waiting_for_username = State()


@payment_router.callback_query(F.data == "trial:start")
async def on_trial_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        return
    await state.set_state(TrialStates.waiting_for_username)
    await callback.message.answer("Пробный краткий отчёт. Пришлите @username или ссылку t.me/")
    await callback.answer()


@payment_router.message(TrialStates.waiting_for_username)
async def on_trial_username(message: Message, state: FSMContext) -> None:
    username_or_link = (message.text or "").strip()
    if not username_or_link:
        await message.answer("Не распознал канал. Пришлите @username или ссылку")
        return
    import re
    m = re.search(r"(?:https?://t\.me/)?@?([A-Za-z0-9_]{4,})", username_or_link)
    if not m:
        await message.answer("Некорректный формат. Используйте @username или ссылку t.me/")
        await state.clear()
        return
    username = m.group(1)

    # Проверяем, использован ли пробный отчёт этим пользователем
    async for session in get_async_session():
        user = await get_or_create_user(session, message.from_user.id, message.from_user.username)
        res_flag = await session.execute(select(UserFlag).where(UserFlag.user_id == user.id))
        flag = res_flag.scalar_one_or_none()
        if flag and flag.trial_used_at is not None:
            await message.answer("Пробный отчёт уже использован. Купите пакет: /buy", reply_markup=pricing_keyboard().as_markup())
            await state.clear()
            return

    # Получаем данные, готовим короткий текстовый отчёт, без списания и без PDF
    try:
        data = analysis_cache.get(username)
        if not data:
            data = await get_channel_info(username_or_link)
            analysis_cache.set(username, data, ttl_seconds=600)
    except Exception as exc:
        await message.answer(f"Не удалось получить данные канала: {exc}")
        await state.clear()
        return

    # Собираем краткий отчёт: только основные метрики
    from ..services.report_generator import generate_text_report
    text = await generate_text_report({
        **data,
        "top_posts": [],  # убираем топ-посты для краткого отчёта
        "ad_price_estimate": 0,  # убираем цену рекламы
    })
    await message.answer(text)

    # Помечаем пробный отчёт как использованный
    async for session in get_async_session():
        user = await get_or_create_user(session, message.from_user.id, message.from_user.username)
        res_flag = await session.execute(select(UserFlag).where(UserFlag.user_id == user.id))
        flag = res_flag.scalar_one_or_none()
        if not flag:
            flag = UserFlag(user_id=user.id)
            session.add(flag)
            await session.flush()
        flag.trial_used_at = datetime.utcnow()
        await session.commit()

    await state.clear()


@payment_router.callback_query(F.data.startswith("buy:"))
async def on_buy_click(callback: CallbackQuery) -> None:
    if not callback.message:
        return
    product_code = callback.data.split(":", 1)[1]

    if product_code not in PRICING:
        await callback.message.answer("Неизвестный пакет. Используйте /buy для выбора тарифа.")
        await callback.answer()
        return

    async for session in get_async_session():
        user = await get_or_create_user(session, callback.from_user.id, callback.from_user.username)
        amount_rub, credits = PRICING[product_code]

        try:
            payment_id, url = await create_payment_link(user_id=user.id or 0, product_code=product_code)
        except Exception as exc:
            await callback.message.answer(f"Ошибка создания платежа: {exc}")
            await callback.answer()
            return

        p = Payment(
            user_id=user.id,
            amount=amount_rub,
            currency="RUB",
            product_code=product_code,
            external_id=payment_id,
            status="pending",
        )
        session.add(p)
        await session.commit()

    await callback.message.answer(
        "Перейдите по ссылке для оплаты:\n" + url + "\nПосле оплаты нажмите кнопку ниже, чтобы проверить статус.",
        reply_markup=InlineKeyboardBuilder().button(text="Проверить оплату", callback_data=f"chk:{payment_id}").as_markup(),
    )
    await callback.answer()


@payment_router.callback_query(F.data.startswith("chk:"))
async def on_check_payment(callback: CallbackQuery) -> None:
    if not callback.message:
        return
    payment_id = callback.data.split(":", 1)[1]

    async for session in get_async_session():
        res = await session.execute(select(Payment).where(Payment.external_id == payment_id))
        p: Payment | None = res.scalar_one_or_none()
        if not p:
            await callback.message.answer("Платеж не найден")
            await callback.answer()
            return

        ok = False
        try:
            ok = await check_payment(payment_id)
        except Exception as exc:
            await callback.message.answer(f"Ошибка проверки платежа: {exc}")
            await callback.answer()
            return

        if ok:
            if p.status != "succeeded":
                p.status = "succeeded"
                from ..models.user import User
                user_res2 = await session.execute(select(User).where(User.id == p.user_id))
                user = user_res2.scalar_one()
                credits = PRICING[p.product_code][1]
                await add_balance(session, user, credits)
                await add_spent(session, user, float(p.amount))
                await session.commit()

            await callback.message.answer("Оплата подтверждена ✅. Баланс пополнен.")
        else:
            await callback.message.answer("Оплата ещё не завершена. Попробуйте позже.")

    await callback.answer()


@payment_router.callback_query(F.data.startswith("pdf:"))
async def on_generate_pdf(callback: CallbackQuery) -> None:
    if not callback.message:
        return
    username = callback.data.split(":", 1)[1]

    async for session in get_async_session():
        user = await get_or_create_user(session, callback.from_user.id, callback.from_user.username)
        if not await spend_balance(session, user, 1):
            kb = pricing_keyboard_links().as_markup() if settings.payment_mode == "links" else pricing_keyboard().as_markup()
            await callback.message.answer("На балансе нет отчетов. Купите пакет: /buy", reply_markup=kb)
            await callback.answer()
            return
        await session.commit()

    data = analysis_cache.get(username)
    if not data:
        try:
            data = await get_channel_info(username)
        except Exception as exc:
            await callback.message.answer(f"Не удалось получить данные для PDF: {exc}")
            await callback.answer()
            return

    try:
        pdf_bytes = generate_pdf_report(data)
        doc = BufferedInputFile(pdf_bytes, filename=f"report_{username}.pdf")
        await callback.message.answer_document(document=doc, caption="Подробный PDF-отчет")
    except Exception as exc:
        await callback.message.answer(f"Ошибка генерации/отправки PDF: {exc}")

    await callback.answer()

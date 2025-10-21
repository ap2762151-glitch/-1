from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..services.telegram_parser import get_channel_info, ChannelNotFoundError, ChannelPrivateError, NotChannelError
from ..services.report_generator import generate_text_report, generate_premium_report
from ..services.cache_service import analysis_cache
from ..models import get_async_session
from ..services.user_service import get_or_create_user, spend_balance
from ..services.history_service import upsert_today_snapshot, compute_30d_growth


analyze_router = Router()


class AnalyzeStates(StatesGroup):
    waiting_for_channel = State()


def buy_keyboard() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="Купить отчеты", callback_data="buy:menu")
    kb.adjust(1)
    return kb


def result_keyboard(username: str) -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="Скачать PDF (спишется 1 отчет)", callback_data=f"pdf:{username}")
    kb.adjust(1)
    return kb


@analyze_router.message(Command("analyze"))
async def cmd_analyze(message: Message, state: FSMContext) -> None:
    await state.set_state(AnalyzeStates.waiting_for_channel)
    await message.answer("Пришлите ссылку или @username канала для анализа")


@analyze_router.message(AnalyzeStates.waiting_for_channel, F.text)
async def handle_channel_username(message: Message, state: FSMContext) -> None:
    username_or_link = (message.text or "").strip()
    if not username_or_link:
        await message.answer("Не распознал канал. Пришлите @username или ссылку")
        return

    import re
    m = re.search(r"(?:https?://t\.me/)?@?([A-Za-z0-9_]{4,})", username_or_link)
    if not m:
        await message.answer("Некорректный формат канала. Используйте @username или ссылку t.me/")
        await state.clear()
        return
    username = m.group(1)

    cached = analysis_cache.get(username)
    if cached:
        # Если в кеше лежит mock с ошибкой про НЕ канал — не списываем и сообщаем
        err_text = str(cached.get("error", "")).lower()
        if cached.get("data_source") == "mock" and (
            "не канал" in err_text or "пользователь" in err_text or "not a channel" in err_text
        ):
            await message.answer(f"⚠️ @{username} — это пользователь/чат, а не канал. Пришлите @username канала (например: t.me/username)")
            await state.clear()
            return

        # Любые mock-данные показываем бесплатно и без PDF-кнопки
        if cached.get("data_source") == "mock":
            report = await generate_text_report(cached)
            await message.answer(report)
            await state.clear()
            return

        # Require 1 report credit before showing any analysis (including cached)
        async for session in get_async_session():
            user = await get_or_create_user(session, message.from_user.id, message.from_user.username)
            if not await spend_balance(session, user, 1):
                await message.answer("На балансе нет отчетов. Купите пакет: /buy", reply_markup=buy_keyboard().as_markup())
                await state.clear()
                return
            await session.commit()

        report = await generate_premium_report(cached)
        await message.answer(report, reply_markup=result_keyboard(username).as_markup())
        await state.clear()
        return

    try:
        channel_data = await get_channel_info(username_or_link)
    except ChannelNotFoundError as e:
        await message.answer(f"❌ {e}")
        await state.clear()
        return
    except ChannelPrivateError as e:
        await message.answer(f"🔒 {e}")
        await state.clear()
        return
    except NotChannelError as e:
        await message.answer(f"⚠️ {e}. Пришлите @username канала (например: t.me/username)")
        await state.clear()
        return
    except Exception as exc:
        await message.answer(f"Не удалось получить данные канала: {exc}")
        await state.clear()
        return

    # If telethon data, save snapshot and try compute real 30d growth
    if channel_data.get("data_source") == "telethon":
        async for session in get_async_session():
            try:
                await upsert_today_snapshot(session, username, int(channel_data.get("subscribers_count", 0)))
                growth = await compute_30d_growth(session, username, int(channel_data.get("subscribers_count", 0)))
                await session.commit()
            except Exception:
                growth = None
            if growth is not None:
                channel_data["subscribers_growth_30d"] = [growth]  # render as +N
                channel_data["growth_status"] = "ok"

    # Любые mock-данные показываем бесплатно и без PDF-кнопки
    if channel_data.get("data_source") == "mock":
        analysis_cache.set(username, channel_data, ttl_seconds=600)
        report = await generate_text_report(channel_data)
        await message.answer(report)
        await state.clear()
        return

    # Require 1 report credit before showing analysis
    async for session in get_async_session():
        user = await get_or_create_user(session, message.from_user.id, message.from_user.username)
        if not await spend_balance(session, user, 1):
            await message.answer("На балансе нет отчетов. Купите пакет: /buy", reply_markup=buy_keyboard().as_markup())
            await state.clear()
            return
        await session.commit()

    analysis_cache.set(username, channel_data, ttl_seconds=600)

    report = await generate_premium_report(channel_data)
    await message.answer(report, reply_markup=result_keyboard(username).as_markup())
    await state.clear()

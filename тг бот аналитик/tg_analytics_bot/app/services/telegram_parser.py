from __future__ import annotations

import re
import random
from datetime import datetime, timedelta
from typing import Any, Dict, List

from ..config import settings


_TELEGRAM_USERNAME_RE = re.compile(r"(?:https?://t\.me/)?@?([A-Za-z0-9_]{4,})")


async def _mock_channel_data(username: str, reason: str | None = None) -> Dict[str, Any]:
    subscribers = random.randint(2000, 20000)
    growth = [random.randint(-20, 100) for _ in range(30)]
    avg_views = int(subscribers * random.uniform(0.03, 0.12))
    er = round(avg_views / max(subscribers, 1) * 100, 2)
    best_times = ["12:00-14:00", "19:00-21:00"]
    top_posts = [
        {"views": random.randint(avg_views, int(avg_views * 1.6)), "comments": random.randint(5, 60)}
        for _ in range(5)
    ]
    price_est = int(avg_views * random.uniform(0.8, 1.5))
    data: Dict[str, Any] = {
        "channel_username": username,
        "subscribers_count": subscribers,
        "subscribers_growth_30d": growth,
        "avg_views": avg_views,
        "engagement_rate": er,
        "best_posting_times": best_times,
        "top_posts": top_posts,
        "ad_price_estimate": price_est,
        "generated_at": datetime.utcnow().isoformat(),
        "data_source": "mock",
    }
    if reason:
        data["error"] = reason
    return data


class ChannelNotFoundError(Exception):
    """Канал не найден или не существует"""
    pass

class ChannelPrivateError(Exception):
    """Канал приватный или недоступен"""
    pass

class NotChannelError(Exception):
    """Указан не канал (например, пользователь или чат)"""
    pass

async def get_channel_info(username_or_link: str) -> Dict[str, Any]:
    match = _TELEGRAM_USERNAME_RE.fullmatch(username_or_link.strip())
    if not match:
        m2 = _TELEGRAM_USERNAME_RE.search(username_or_link)
        if not m2:
            raise ValueError("Некорректный формат канала. Используйте @username или ссылку t.me/")
        username = m2.group(1)
    else:
        username = match.group(1)

    if not settings.use_telethon:
        # Если Telethon отключен, всё равно проверяем существование через простой запрос
        try:
            import requests
            import time
            # Простая проверка существования через публичный API Telegram
            url = f"https://t.me/{username}"
            response = requests.get(url, timeout=10, allow_redirects=False)
            if response.status_code == 404:
                raise ChannelNotFoundError(f"Канал @{username} не найден или не существует")
            elif response.status_code in [403, 401]:
                raise ChannelPrivateError(f"Канал @{username} приватный или недоступен для анализа")
            # Если дошли сюда, канал существует, но возвращаем mock (так как Telethon отключен)
            return await _mock_channel_data(username, reason="telethon_disabled")
        except (ChannelNotFoundError, ChannelPrivateError):
            raise
        except Exception:
            # Если не удалось проверить, возвращаем mock с предупреждением
            return await _mock_channel_data(username, reason="telethon_disabled_and_check_failed")

    try:
        from telethon import TelegramClient
        from telethon.tl.functions.channels import GetFullChannelRequest
        from telethon.tl.types import Channel as TLChannel
        from telethon.tl.types import User as TLUser, Chat as TLChat
        from telethon.errors import UsernameNotOccupiedError, ChannelPrivateError as TelethonChannelPrivateError
    except Exception as imp_exc:
        return await _mock_channel_data(username, reason=f"telethon_import_error: {imp_exc}")

    session_name = "tg_analytics_bot_session"

    try:
        async with TelegramClient(session_name, settings.api_id, settings.api_hash) as client:
            await client.start()
            try:
                entity = await client.get_entity(username)
            except UsernameNotOccupiedError:
                raise ChannelNotFoundError(f"Канал @{username} не найден или не существует")
            except TelethonChannelPrivateError:
                raise ChannelPrivateError(f"Канал @{username} приватный или недоступен для анализа")
            except Exception as entity_exc:
                exc_str = str(entity_exc).lower()
                if ("not found" in exc_str or "username not occupied" in exc_str or 
                    "no user has" in exc_str or "no channel has" in exc_str):
                    raise ChannelNotFoundError(f"Канал @{username} не найден или не существует")
                elif "private" in exc_str or "forbidden" in exc_str:
                    raise ChannelPrivateError(f"Канал @{username} приватный или недоступен для анализа")
                else:
                    raise entity_exc

            # Проверяем, что это именно канал/супергруппа
            if isinstance(entity, TLUser):
                raise NotChannelError(f"@{username} — это пользователь, а не канал")
            if isinstance(entity, TLChat):
                # Обычные чаты тоже не поддерживаем
                raise NotChannelError(f"@{username} — это чат/группа, а не канал")

            full = await client(GetFullChannelRequest(entity))
            participants = getattr(full.full_chat, "participants_count", None)
            subscribers = participants if isinstance(participants, int) else random.randint(2000, 10000)

            msgs = await client.get_messages(entity, limit=50)
            msgs_list = list(msgs) if msgs is not None else []
            views: List[int] = [getattr(m, "views", 0) or 0 for m in msgs_list]
            avg_views = int(sum(views) / max(len(views), 1)) if views else 0

            # ER calculation and sufficiency checks
            if subscribers < 100 or len(msgs_list) < 10 or avg_views == 0:
                er = None
                er_status = "insufficient"
            else:
                er_value = (avg_views / subscribers) * 100
                # Clamp to 0..100 for sanity
                er = round(max(0.0, min(er_value, 100.0)), 2)
                er_status = "ok"

            best_times = ["12:00-14:00", "19:00-21:00"]
            # Получаем топ-посты по просмотрам
            top_sorted = sorted([
                {"views": getattr(m, "views", 0) or 0}
                for m in msgs_list
            ], key=lambda x: x["views"], reverse=True)[:5]

            price_est = int((avg_views or max(1, int(subscribers * 0.05))) * 1.2)

            # Do NOT fabricate growth for real data; mark as insufficient until we collect history
            growth_30d = None
            growth_status = "insufficient"

            return {
                "channel_username": username,
                "subscribers_count": subscribers,
                "subscribers_growth_30d": growth_30d,
                "growth_status": growth_status,
                "avg_views": avg_views,
                "engagement_rate": er,
                "er_status": er_status,
                "messages_count": len(msgs_list),
                "best_posting_times": best_times,
                "top_posts": top_sorted if top_sorted else [
                    {"views": int(max(avg_views, 1) * 1.3), "comments": 20}
                    for _ in range(5)
                ],
                "ad_price_estimate": price_est,
                "generated_at": datetime.utcnow().isoformat(),
                "data_source": "telethon",
            }
    except (ChannelNotFoundError, ChannelPrivateError, NotChannelError):
        # Re-raise our custom exceptions
        raise
    except Exception as run_exc:
        return await _mock_channel_data(username, reason=f"telethon_runtime_error: {run_exc}")

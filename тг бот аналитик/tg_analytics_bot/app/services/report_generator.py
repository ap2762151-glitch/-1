from typing import Dict, Any, List


def _format_growth(growth: List[int]) -> str:
    total = sum(growth)
    sign = "+" if total >= 0 else ""
    return f"{sign}{total} за 30 дней"


def _growth_block(channel_data: Dict[str, Any]) -> list[str]:
    data_source = channel_data.get("data_source")
    growth = channel_data.get("subscribers_growth_30d")
    growth_status = channel_data.get("growth_status")

    if data_source == "mock" and isinstance(growth, list):
        return [f"👥 Подписчики: {channel_data.get('subscribers_count', 0)} ({_format_growth(growth)})"]

    if growth_status == "insufficient" or growth is None:
        return [
            f"👥 Подписчики: {channel_data.get('subscribers_count', 0)} (-)",
            "ℹ️ Недостаточно данных для расчёта прироста за 30 дней."
            " Мы собираем статистику и скоро покажем реальную динамику."
        ]

    if isinstance(growth, list):
        return [f"👥 Подписчики: {channel_data.get('subscribers_count', 0)} ({_format_growth(growth)})"]

    return [f"👥 Подписчики: {channel_data.get('subscribers_count', 0)} (-)"]


def _er_block(channel_data: Dict[str, Any]) -> list[str]:
    er = channel_data.get("engagement_rate")
    er_status = channel_data.get("er_status")
    messages_count = channel_data.get("messages_count")
    subs = channel_data.get("subscribers_count", 0)

    if er is None or er_status == "insufficient":
        note = (
            "ℹ️ Недостаточно данных для корректного ER (мало постов/просмотров/подписчиков)."
            " Продолжим собирать статистику и отобразим ER позже."
        )
        return ["📈 Engagement Rate: -", note]

    return [f"📈 Engagement Rate: {er}%"]


async def generate_premium_report(channel_data: Dict[str, Any]) -> str:
    """Генерация премиум-отчёта с детальной аналитикой"""
    username = channel_data.get("channel_username", "unknown")
    subs = channel_data.get("subscribers_count", 0)
    avg_views = channel_data.get("avg_views", 0)
    er = channel_data.get("engagement_rate")
    er_status = channel_data.get("er_status")
    messages_count = channel_data.get("messages_count", 0)
    top_posts = channel_data.get("top_posts", [])
    price = channel_data.get("ad_price_estimate", 0)
    data_source = channel_data.get("data_source", "unknown")
    growth = channel_data.get("subscribers_growth_30d")
    growth_status = channel_data.get("growth_status")

    lines: list[str] = []
    lines.append("🎯 ПРЕМИУМ АНАЛИТИКА КАНАЛА")
    lines.append(f"📱 @{username}")
    lines.append("=" * 50)
    lines.append("")

    # Детальная статистика подписчиков
    lines.append("👥 АУДИТОРИЯ И РОСТ")
    lines.append(f"• Текущая аудитория: {subs:,} подписчиков")
    
    if growth_status == "ok" and isinstance(growth, list) and len(growth) > 0:
        total_growth = sum(growth)
        avg_daily = total_growth / len(growth)
        growth_rate = (total_growth / max(subs - total_growth, 1)) * 100
        lines.append(f"• Прирост за 30 дней: {total_growth:+,} ({growth_rate:+.1f}%)")
        lines.append(f"• Средний прирост: {avg_daily:+.0f} подписчиков/день")
        
        # Анализ тренда
        if len(growth) >= 7:
            recent_week = sum(growth[-7:])
            previous_week = sum(growth[-14:-7]) if len(growth) >= 14 else recent_week
            trend = "📈 растущий" if recent_week > previous_week else "📉 падающий" if recent_week < previous_week else "➡️ стабильный"
            lines.append(f"• Тренд роста: {trend}")
    else:
        lines.append("• Данные о росте: собираем статистику...")
    
    lines.append("")

    # Детальный анализ вовлечённости
    lines.append("📊 ВОВЛЕЧЁННОСТЬ И КОНТЕНТ")
    if er is not None and er_status == "ok":
        lines.append(f"• Engagement Rate: {er}%")
        
        # Оценка качества ER
        if er >= 5:
            er_quality = "🔥 Отличный"
        elif er >= 3:
            er_quality = "✅ Хороший"
        elif er >= 1:
            er_quality = "⚠️ Средний"
        else:
            er_quality = "❌ Низкий"
        lines.append(f"• Качество ER: {er_quality}")
        
        # Сравнение с индустрией
        if subs >= 100000:
            industry_benchmark = "2-4%"
        elif subs >= 10000:
            industry_benchmark = "3-6%"
        else:
            industry_benchmark = "4-8%"
        lines.append(f"• Индустрийный бенчмарк: {industry_benchmark}")
    else:
        lines.append("• Engagement Rate: недостаточно данных")
    
    lines.append(f"• Проанализировано постов: {messages_count}")
    lines.append(f"• Средние просмотры: {max(int(avg_views*0.85), 1):,}-{int(avg_views*1.15):,}")
    
    # Коэффициент вирусности
    if top_posts and len(top_posts) > 0:
        max_views = max(p.get("views", 0) for p in top_posts)
        viral_coeff = max_views / max(avg_views, 1)
        lines.append(f"• Коэффициент вирусности: {viral_coeff:.1f}x")
    
    lines.append("")

    # Детальный анализ топ-контента
    if top_posts and len(top_posts) > 0:
        lines.append("🔥 ТОП-КОНТЕНТ АНАЛИЗ")
        # Получаем общий ER канала
        channel_er = channel_data.get('engagement_rate', 0)
        er_status = channel_data.get('er_status')
        
        for idx, post in enumerate(top_posts[:5], 1):
            views = post.get("views", 0)
            
            # Используем общий ER канала для определения типа контента
            if er_status == 'insufficient' or channel_er is None:
                content_type = "👀 Информационный"
                er_display = "N/A"
            else:
                # Определяем тип контента по общему ER канала
                if channel_er >= 5:
                    content_type = "💬 Дискуссионный"
                elif channel_er >= 2:
                    content_type = "👍 Популярный"
                else:
                    content_type = "👀 Информационный"
                er_display = f"{channel_er}%"
            
            lines.append(f"{idx}. {views:,} просмотров | {er_display} ER | {content_type}")
        
        lines.append("")

    # Профессиональные инсайты
    lines.append("💡 ПРОФЕССИОНАЛЬНЫЕ ИНСАЙТЫ")
    
    # Анализ размера аудитории
    if subs >= 1000000:
        audience_tier = "мега-канал"
        monetization_potential = "очень высокий"
    elif subs >= 100000:
        audience_tier = "крупный канал"
        monetization_potential = "высокий"
    elif subs >= 10000:
        audience_tier = "средний канал"
        monetization_potential = "средний"
    else:
        audience_tier = "малый канал"
        monetization_potential = "низкий"
    
    lines.append(f"• Тип канала: {audience_tier}")
    lines.append(f"• Потенциал монетизации: {monetization_potential}")
    
    # Рекомендации по контенту
    if er is not None and er_status == "ok":
        if er < 2:
            lines.append("• Рекомендация: увеличить интерактивность контента")
        elif er > 6:
            lines.append("• Рекомендация: отличная вовлечённость, масштабируйте успешные форматы")
        else:
            lines.append("• Рекомендация: стабильная аудитория, экспериментируйте с новыми форматами")
    
    lines.append("")

    # Детальная оценка рекламы
    if price > 0:
        lines.append("💰 МОНЕТИЗАЦИЯ И РЕКЛАМА")
        lines.append(f"• Стоимость поста: {int(price*0.9):,} - {int(price*1.2):,} руб")
        lines.append(f"• Стоимость дня: {int(price*1.8):,} - {int(price*2.4):,} руб")
        
        # Расчёт ROI для рекламодателей
        if er is not None and er_status == "ok":
            cpm = (price * 1000) / max(avg_views, 1)
            lines.append(f"• CPM: {cpm:.0f} руб/1000 просмотров")
            
            if cpm < 50:
                roi_rating = "отличный"
            elif cpm < 100:
                roi_rating = "хороший"
            else:
                roi_rating = "средний"
            lines.append(f"• ROI для рекламодателей: {roi_rating}")
        
        lines.append("")

    # Прогнозы и тренды
    lines.append("🔮 ПРОГНОЗЫ И ТРЕНДЫ")
    if growth_status == "ok" and isinstance(growth, list) and len(growth) > 0:
        total_growth = sum(growth)
        if total_growth > 0:
            projected_month = subs + (total_growth * 1.2)  # +20% к текущему росту
            lines.append(f"• Прогноз на месяц: {projected_month:,.0f} подписчиков")
        else:
            lines.append("• Прогноз: стагнация аудитории")
    else:
        lines.append("• Прогноз: недостаточно данных для прогнозирования")
    
    lines.append("")

    # Техническая информация
    lines.append("⚙️ ТЕХНИЧЕСКАЯ ИНФОРМАЦИЯ")
    lines.append(f"• Источник данных: {data_source}")
    lines.append(f"• Время анализа: {channel_data.get('generated_at', 'N/A')}")
    lines.append("• Отчёт сгенерирован системой аналитики Telegram-каналов")

    return "\n".join(lines)


async def generate_text_report(channel_data: Dict[str, Any]) -> str:
    username = channel_data.get("channel_username", "unknown")
    avg_views = channel_data.get("avg_views", 0)
    times = channel_data.get("best_posting_times", [])
    top_posts = channel_data.get("top_posts", [])
    price = channel_data.get("ad_price_estimate", 0)
    data_source = channel_data.get("data_source", "unknown")
    error_reason = channel_data.get("error")

    lines: list[str] = []
    lines.append(f"📊 АНАЛИТИКА КАНАЛА: @{username}")
    lines.append("")

    lines.extend(_growth_block(channel_data))
    lines.extend(_er_block(channel_data))
    lines.append(f"👀 Средние просмотры: {max(int(avg_views*0.85), 1)}-{int(avg_views*1.15)}")
    lines.append("")

    if times:
        lines.append("🕐 Лучшее время для постов:")
        for t in times:
            lines.append(f"• {t}")
        lines.append("")
    if top_posts:
        lines.append("🔥 Топ-5 постов:")
        for idx, p in enumerate(top_posts[:5], start=1):
            views = p.get("views", 0)
            lines.append(f"{idx}. {views} просмотров")
        lines.append("")
    if price:
        lines.append("💸 Оценка стоимости рекламы:")
        lines.append(f"• Пост: {int(price*0.9)} - {int(price*1.2)} руб")
        lines.append(f"• Весь день: {int(price*1.8)} - {int(price*2.4)} руб")

    lines.append("")
    lines.append(f"Источник данных: {data_source}")
    if data_source == "mock" and error_reason:
        lines.append(f"Причина mock: {error_reason}")

    return "\n".join(lines)

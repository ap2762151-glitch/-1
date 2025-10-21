from __future__ import annotations

from io import BytesIO
from typing import Dict, Any, Optional
from pathlib import Path
import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY


def _register_cyrillic_font() -> Optional[str]:
    # Try bundled font first (put DejaVuSans.ttf into tg_analytics_bot/app/assets/)
    candidates = [
        Path(__file__).resolve().parent.parent / "assets" / "DejaVuSans.ttf",
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/Library/Fonts/Arial.ttf"),
    ]
    for path in candidates:
        try:
            if path.exists():
                pdfmetrics.registerFont(TTFont("AppCyr", str(path)))
                return "AppCyr"
        except Exception:
            continue
    return None


def generate_pdf_report(channel_data: Dict[str, Any]) -> bytes:
    """Генерация премиум PDF-отчёта с детальной аналитикой"""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, 
        pagesize=A4, 
        leftMargin=20*mm, 
        rightMargin=20*mm, 
        topMargin=20*mm, 
        bottomMargin=20*mm
    )

    # Регистрируем шрифт
    font_name = _register_cyrillic_font()
    
    # Создаём кастомные стили
    styles = getSampleStyleSheet()
    custom_styles = _create_custom_styles(font_name)
    
    story = []
    
    # Заголовок с датой
    current_date = datetime.now().strftime("%d.%m.%Y %H:%M")
    story.append(Paragraph("ПРЕМИУМ АНАЛИТИКА КАНАЛА", custom_styles['title']))
    story.append(Spacer(1, 12))
    
    # Информация о канале
    username = channel_data.get('channel_username', 'unknown')
    story.append(Paragraph(f"Канал: @{username}", custom_styles['channel_name']))
    story.append(Paragraph(f"Дата анализа: {current_date}", custom_styles['date']))
    story.append(Spacer(1, 16))
    
    # Основные метрики в таблице
    story.append(Paragraph("ОСНОВНЫЕ ПОКАЗАТЕЛИ", custom_styles['section_header']))
    story.append(Spacer(1, 8))
    
    metrics_data = _build_metrics_table(channel_data)
    if metrics_data:
        metrics_table = Table(metrics_data, colWidths=[80*mm, 80*mm])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86AB')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), font_name or 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8F9FA')),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 16))
    
    # Детальная аналитика
    story.append(Paragraph("ДЕТАЛЬНАЯ АНАЛИТИКА", custom_styles['section_header']))
    story.append(Spacer(1, 8))
    
    # Анализ роста
    _add_growth_analysis(story, channel_data, custom_styles)
    story.append(Spacer(1, 12))
    
    # Анализ вовлечённости
    _add_engagement_analysis(story, channel_data, custom_styles)
    story.append(Spacer(1, 12))
    
    # Анализ контента
    _add_content_analysis(story, channel_data, custom_styles)
    story.append(Spacer(1, 12))
    
    # Монетизация
    _add_monetization_analysis(story, channel_data, custom_styles)
    story.append(Spacer(1, 12))
    
    # Рекомендации
    _add_recommendations(story, channel_data, custom_styles)
    story.append(Spacer(1, 16))
    
    # Источник данных
    data_source = channel_data.get('data_source', 'unknown')
    story.append(Paragraph(f"Источник данных: {data_source}", custom_styles['footer']))
    
    # Предупреждение о шрифте
    if not font_name:
        story.append(Spacer(1, 8))
        story.append(Paragraph(
            "Внимание: в системе не найден шрифт с поддержкой кириллицы. "
            "Добавьте DejaVuSans.ttf в папку assets/ для корректного отображения.",
            custom_styles['warning']
        ))

    doc.build(story)
    buf.seek(0)
    return buf.read()


def _create_custom_styles(font_name: Optional[str]) -> Dict[str, ParagraphStyle]:
    """Создание кастомных стилей для PDF"""
    base_font = font_name or 'Helvetica'
    
    return {
        'title': ParagraphStyle(
            'CustomTitle',
            parent=getSampleStyleSheet()['Title'],
            fontName=base_font,
            fontSize=24,
            textColor=colors.HexColor('#1A365D'),
            alignment=TA_CENTER,
            spaceAfter=12
        ),
        'channel_name': ParagraphStyle(
            'ChannelName',
            parent=getSampleStyleSheet()['Normal'],
            fontName=base_font,
            fontSize=16,
            textColor=colors.HexColor('#2D3748'),
            alignment=TA_CENTER,
            spaceAfter=6
        ),
        'date': ParagraphStyle(
            'Date',
            parent=getSampleStyleSheet()['Normal'],
            fontName=base_font,
            fontSize=10,
            textColor=colors.HexColor('#718096'),
            alignment=TA_CENTER,
            spaceAfter=12
        ),
        'section_header': ParagraphStyle(
            'SectionHeader',
            parent=getSampleStyleSheet()['Heading2'],
            fontName=base_font,
            fontSize=14,
            textColor=colors.HexColor('#2E86AB'),
            spaceAfter=8
        ),
        'metric_label': ParagraphStyle(
            'MetricLabel',
            parent=getSampleStyleSheet()['Normal'],
            fontName=base_font,
            fontSize=10,
            textColor=colors.HexColor('#4A5568'),
            alignment=TA_CENTER
        ),
        'metric_value': ParagraphStyle(
            'MetricValue',
            parent=getSampleStyleSheet()['Normal'],
            fontName=base_font,
            fontSize=12,
            textColor=colors.HexColor('#2D3748'),
            alignment=TA_CENTER
        ),
        'analysis_text': ParagraphStyle(
            'AnalysisText',
            parent=getSampleStyleSheet()['Normal'],
            fontName=base_font,
            fontSize=10,
            textColor=colors.HexColor('#2D3748'),
            alignment=TA_JUSTIFY,
            spaceAfter=6,
            leftIndent=10
        ),
        'footer': ParagraphStyle(
            'Footer',
            parent=getSampleStyleSheet()['Normal'],
            fontName=base_font,
            fontSize=9,
            textColor=colors.HexColor('#718096'),
            alignment=TA_CENTER,
            spaceAfter=6
        ),
        'warning': ParagraphStyle(
            'Warning',
            parent=getSampleStyleSheet()['Normal'],
            fontName=base_font,
            fontSize=9,
            textColor=colors.HexColor('#E53E3E'),
            alignment=TA_CENTER,
            spaceAfter=6
        )
    }


def _build_metrics_table(channel_data: Dict[str, Any]) -> list:
    """Построение таблицы основных метрик"""
    subs = channel_data.get('subscribers_count', 0)
    er = channel_data.get('engagement_rate')
    avg_views = channel_data.get('avg_views', 0)
    growth = channel_data.get('subscribers_growth_30d')
    growth_status = channel_data.get('growth_status')
    
    # Подготовка данных для таблицы
    data = [
        ['МЕТРИКА', 'ЗНАЧЕНИЕ'],
    ]
    
    # Подписчики
    if growth_status == 'insufficient' or growth is None:
        subs_text = f"{subs:,}".replace(',', ' ')
    else:
        total_growth = sum(growth)
        sign = "+" if total_growth >= 0 else ""
        subs_text = f"{subs:,} ({sign}{total_growth:,})".replace(',', ' ')
    data.append(['Подписчики', subs_text])
    
    # Engagement Rate
    if er is None or channel_data.get('er_status') == 'insufficient':
        er_text = "Недостаточно данных"
    else:
        er_text = f"{er}%"
    data.append(['Engagement Rate', er_text])
    
    # Средние просмотры
    views_min = max(int(avg_views * 0.85), 1)
    views_max = int(avg_views * 1.15)
    data.append(['Средние просмотры', f"{views_min:,} - {views_max:,}".replace(',', ' ')])
    
    # Оценка стоимости рекламы
    price = channel_data.get('ad_price_estimate', 0)
    if price > 0:
        price_min = int(price * 0.9)
        price_max = int(price * 1.2)
        data.append(['Стоимость рекламы', f"{price_min:,} - {price_max:,} ₽".replace(',', ' ')])
    
    return data


def _add_growth_analysis(story: list, channel_data: Dict[str, Any], styles: Dict[str, ParagraphStyle]) -> None:
    """Добавление анализа роста"""
    growth = channel_data.get('subscribers_growth_30d')
    growth_status = channel_data.get('growth_status')
    
    story.append(Paragraph("Анализ роста подписчиков", styles['section_header']))
    
    if growth_status == 'insufficient' or growth is None:
        story.append(Paragraph(
            "• Недостаточно данных для расчёта прироста за 30 дней<br/>"
            "• Мы собираем статистику для будущих анализов<br/>"
            "• Рекомендуем повторить анализ через несколько дней",
            styles['analysis_text']
        ))
    else:
        total_growth = sum(growth)
        avg_daily = total_growth / 30 if total_growth else 0
        growth_trend = "положительный" if total_growth > 0 else "отрицательный" if total_growth < 0 else "стабильный"
        
        story.append(Paragraph(
            f"• Общий прирост за 30 дней: {total_growth:+,} подписчиков<br/>"
            f"• Средний дневной прирост: {avg_daily:+.1f} подписчиков<br/>"
            f"• Тренд роста: {growth_trend}<br/>"
            f"• Темп роста: {(total_growth/30):+.1f} подписчиков/день",
            styles['analysis_text']
        ))


def _add_engagement_analysis(story: list, channel_data: Dict[str, Any], styles: Dict[str, ParagraphStyle]) -> None:
    """Добавление анализа вовлечённости"""
    er = channel_data.get('engagement_rate')
    er_status = channel_data.get('er_status')
    avg_views = channel_data.get('avg_views', 0)
    
    story.append(Paragraph("Анализ вовлечённости", styles['section_header']))
    
    if er is None or er_status == 'insufficient':
        story.append(Paragraph(
            "• Недостаточно данных для расчёта Engagement Rate<br/>"
            "• Нужно больше постов для точного анализа<br/>"
            "• Рекомендуем активнее публиковать контент",
            styles['analysis_text']
        ))
    else:
        er_level = "высокий" if er > 5 else "средний" if er > 2 else "низкий"
        story.append(Paragraph(
            f"• Engagement Rate: {er}% ({er_level} уровень)<br/>"
            f"• Средние просмотры: {avg_views:,.0f}<br/>"
            f"• Активность аудитории: {'высокая' if er > 3 else 'средняя' if er > 1 else 'низкая'}<br/>"
            f"• Рекомендация: {'отличная работа!' if er > 5 else 'можно улучшить контент' if er > 2 else 'нужно повысить качество постов'}",
            styles['analysis_text']
        ))


def _add_content_analysis(story: list, channel_data: Dict[str, Any], styles: Dict[str, ParagraphStyle]) -> None:
    """Добавление анализа контента"""
    top_posts = channel_data.get('top_posts', [])
    best_times = channel_data.get('best_posting_times', [])
    
    story.append(Paragraph("Анализ контента", styles['section_header']))
    
    if top_posts:
        story.append(Paragraph("Топ-5 постов по просмотрам:", styles['analysis_text']))
        # Получаем общий ER канала
        channel_er = channel_data.get('engagement_rate', 0)
        er_status = channel_data.get('er_status')
        
        for idx, post in enumerate(top_posts[:5], 1):
            views = post.get('views', 0)
            
            # Используем общий ER канала для определения типа контента
            if er_status == 'insufficient' or channel_er is None:
                content_type = "Информационный"
                er_display = "N/A"
            else:
                # Определяем тип контента по общему ER канала
                if channel_er >= 5:
                    content_type = "Дискуссионный"
                elif channel_er >= 2:
                    content_type = "Популярный"
                else:
                    content_type = "Информационный"
                er_display = f"{channel_er}%"
            
            story.append(Paragraph(
                f"{idx}. {views:,} просмотров | {er_display} ER | {content_type}".replace(',', ' '),
                styles['analysis_text']
            ))
    else:
        story.append(Paragraph("• Недостаточно данных о топ-постах", styles['analysis_text']))
    
    if best_times:
        story.append(Paragraph("Лучшее время для публикации:", styles['analysis_text']))
        for time_slot in best_times:
            story.append(Paragraph(f"• {time_slot}", styles['analysis_text']))


def _add_monetization_analysis(story: list, channel_data: Dict[str, Any], styles: Dict[str, ParagraphStyle]) -> None:
    """Добавление анализа монетизации"""
    price = channel_data.get('ad_price_estimate', 0)
    subs = channel_data.get('subscribers_count', 0)
    
    story.append(Paragraph("Анализ монетизации", styles['section_header']))
    
    if price > 0:
        post_min = int(price * 0.9)
        post_max = int(price * 1.2)
        day_min = int(price * 1.8)
        day_max = int(price * 2.4)
        
        story.append(Paragraph(
            f"• Стоимость рекламного поста: {post_min:,} - {post_max:,} ₽<br/>"
            f"• Стоимость рекламы на весь день: {day_min:,} - {day_max:,} ₽<br/>"
            f"• Потенциальный месячный доход: {int(price * 15):,} - {int(price * 25):,} ₽<br/>"
            f"• Стоимость за 1000 подписчиков: {int(price * 1000 / subs):,} ₽".replace(',', ' '),
            styles['analysis_text']
        ))
    else:
        story.append(Paragraph(
            "• Недостаточно данных для оценки стоимости рекламы<br/>"
            "• Нужно больше активности для точного расчёта",
            styles['analysis_text']
        ))


def _add_recommendations(story: list, channel_data: Dict[str, Any], styles: Dict[str, ParagraphStyle]) -> None:
    """Добавление рекомендаций"""
    story.append(Paragraph("РЕКОМЕНДАЦИИ", styles['section_header']))
    
    er = channel_data.get('engagement_rate')
    growth = channel_data.get('subscribers_growth_30d')
    growth_status = channel_data.get('growth_status')
    
    recommendations = []
    
    # Рекомендации по вовлечённости
    if er is not None and er < 2:
        recommendations.append("• Повысить качество контента для увеличения вовлечённости")
    elif er is not None and er > 5:
        recommendations.append("• Отличная вовлечённость! Продолжайте в том же духе")
    
    # Рекомендации по росту
    if growth_status == 'insufficient':
        recommendations.append("• Увеличить частоту публикаций для накопления статистики")
    elif growth and sum(growth) < 0:
        recommendations.append("• Проанализировать причины оттока подписчиков")
    
    # Общие рекомендации
    recommendations.extend([
        "• Регулярно анализировать статистику канала",
        "• Экспериментировать с форматами контента",
        "• Взаимодействовать с аудиторией в комментариях"
    ])
    
    for rec in recommendations:
        story.append(Paragraph(rec, styles['analysis_text']))

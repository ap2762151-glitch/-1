"""
Автоматическая обработка платежей и выдача отчетов
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from ..models import get_async_session
from ..models.payment import Payment
from ..models.user import User
from ..services.user_service import add_balance, add_spent
from ..services.payment_service import check_payment, PRICING
from ..config import settings

logger = logging.getLogger(__name__)


class AutoPaymentProcessor:
    """Класс для автоматической обработки платежей"""
    
    def __init__(self):
        self.is_running = False
        self.check_interval = 300  # Проверка каждые 5 минут
    
    async def start(self):
        """Запуск автоматической обработки платежей"""
        if self.is_running:
            return
        
        self.is_running = True
        logger.info("🚀 Запуск автоматической обработки платежей")
        
        while self.is_running:
            try:
                await self.process_pending_payments()
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"❌ Ошибка в обработке платежей: {e}")
                await asyncio.sleep(60)  # Пауза при ошибке
    
    async def stop(self):
        """Остановка обработки"""
        self.is_running = False
        logger.info("⏹️ Остановка автоматической обработки платежей")
    
    async def process_pending_payments(self):
        """Обработка ожидающих платежей"""
        async for session in get_async_session():
            # Получаем все ожидающие платежи
            result = await session.execute(
                select(Payment).where(
                    and_(
                        Payment.status == "pending",
                        Payment.created_at > datetime.utcnow() - timedelta(hours=24)  # Только за последние 24 часа
                    )
                )
            )
            pending_payments = result.scalars().all()
            
            for payment in pending_payments:
                try:
                    await self.check_and_process_payment(session, payment)
                except Exception as e:
                    logger.error(f"❌ Ошибка обработки платежа {payment.external_id}: {e}")
            
            await session.commit()
    
    async def check_and_process_payment(self, session: AsyncSession, payment: Payment):
        """Проверка и обработка конкретного платежа"""
        try:
            # Проверяем статус платежа через API
            is_paid = await check_payment(payment.external_id)
            
            if is_paid and payment.status != "succeeded":
                # Платеж подтвержден - начисляем баланс
                await self.process_successful_payment(session, payment)
                logger.info(f"✅ Платеж {payment.external_id} обработан успешно")
            
        except Exception as e:
            logger.error(f"❌ Ошибка проверки платежа {payment.external_id}: {e}")
    
    async def process_successful_payment(self, session: AsyncSession, payment: Payment):
        """Обработка успешного платежа"""
        # Обновляем статус платежа
        payment.status = "succeeded"
        payment.paid_at = datetime.utcnow()
        
        # Получаем пользователя
        user_result = await session.execute(
            select(User).where(User.id == payment.user_id)
        )
        user = user_result.scalar_one()
        
        # Начисляем баланс
        credits = PRICING[payment.product_code][1]
        await add_balance(session, user, credits)
        await add_spent(session, user, float(payment.amount))
        
        # Отправляем уведомление пользователю
        await self.notify_user_payment_success(user, credits, payment.amount)
        
        # Уведомляем администраторов
        await self.notify_admins_payment(user, payment)
    
    async def notify_user_payment_success(self, user: User, credits: int, amount: float):
        """Уведомление пользователя об успешной оплате"""
        try:
            from ..main import bot  # Импорт бота для отправки сообщений
            
            message = f"""
🎉 <b>Оплата прошла успешно!</b>

💰 Сумма: {amount} руб
📊 Начислено отчетов: {credits}
💳 Ваш баланс пополнен

Теперь вы можете получить подробные PDF-отчеты!
Используйте команду /analyze для анализа каналов.
            """
            
            await bot.send_message(
                chat_id=user.telegram_id,
                text=message,
                parse_mode="HTML"
            )
            
        except Exception as e:
            logger.error(f"❌ Ошибка отправки уведомления пользователю {user.telegram_id}: {e}")
    
    async def notify_admins_payment(self, user: User, payment: Payment):
        """Уведомление администраторов о новом платеже"""
        try:
            from ..main import bot
            
            admin_message = f"""
💰 <b>Новый платеж!</b>

👤 Пользователь: @{user.username or user.telegram_id}
🆔 ID: {user.telegram_id}
💳 Сумма: {payment.amount} {payment.currency}
📦 Пакет: {payment.product_code}
🆔 Платеж: {payment.external_id}
⏰ Время: {payment.paid_at.strftime('%Y-%m-%d %H:%M')}
            """
            
            # Отправляем всем администраторам
            for admin_id in settings.admin_ids:
                try:
                    await bot.send_message(
                        chat_id=admin_id,
                        text=admin_message,
                        parse_mode="HTML"
                    )
                except Exception as e:
                    logger.error(f"❌ Ошибка отправки уведомления админу {admin_id}: {e}")
                    
        except Exception as e:
            logger.error(f"❌ Ошибка уведомления администраторов: {e}")


# Глобальный экземпляр процессора
auto_payment_processor = AutoPaymentProcessor()


async def start_auto_payment_processing():
    """Запуск автоматической обработки платежей"""
    await auto_payment_processor.start()


async def stop_auto_payment_processing():
    """Остановка автоматической обработки платежей"""
    await auto_payment_processor.stop()

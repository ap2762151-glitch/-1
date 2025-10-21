"""
Главный модуль Telegram бота для аналитики каналов
Основная точка входа приложения
"""
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from .config import settings
from .models import create_all
from .services.auto_payment import start_auto_payment_processing, stop_auto_payment_processing


async def on_startup() -> None:
    """Инициализация при запуске бота - создание таблиц БД"""
    await create_all()
    
    # Запуск автоматической обработки платежей
    import asyncio
    asyncio.create_task(start_auto_payment_processing())


async def on_shutdown() -> None:
    """Очистка ресурсов при остановке бота"""
    await stop_auto_payment_processing()


async def main() -> None:
    """Основная функция запуска бота"""
    # Создание экземпляра бота с HTML разметкой
    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    # Импорт и подключение роутеров (обработчиков команд)
    from .handlers.start import start_router      # Обработчик команды /start
    from .handlers.analyze import analyze_router # Обработчик анализа каналов
    from .handlers.payment import payment_router # Обработчик платежей
    from .handlers.admin import admin_router     # Админские команды

    # Подключение всех роутеров к диспетчеру
    dp.include_router(start_router)
    dp.include_router(analyze_router)
    dp.include_router(payment_router)
    dp.include_router(admin_router)

    # Инициализация и запуск бота
    await on_startup()
    try:
        await dp.start_polling(bot)  # Запуск прослушивания сообщений
    finally:
        await on_shutdown()


if __name__ == "__main__":
    asyncio.run(main())

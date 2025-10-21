"""
Конфигурация бота - настройки из переменных окружения
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Загрузка переменных окружения из файла .env
load_dotenv(dotenv_path=Path(".env"))


def getenv_str(name: str, default: str | None = None) -> str:
    """Получение строковой переменной окружения с проверкой обязательности"""
    value = os.getenv(name, default)
    if value is None:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


class Settings:
    """Класс настроек бота - все конфигурационные параметры"""
    
    def __init__(self) -> None:
        # === ОСНОВНЫЕ НАСТРОЙКИ БОТА ===
        self.bot_token: str = getenv_str("BOT_TOKEN")  # Токен бота от @BotFather
        self.api_id: int = int(getenv_str("API_ID"))  # API ID для Telethon
        self.api_hash: str = getenv_str("API_HASH")   # API Hash для Telethon
        
        # === НАСТРОЙКИ БАЗЫ ДАННЫХ ===
        self.database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bot.db")
        
        # === АДМИНИСТРАТОРЫ ===
        admin_ids_env = os.getenv("ADMIN_IDS", "")
        self.admin_ids: list[int] = [int(x) for x in admin_ids_env.split(",") if x.strip().isdigit()]
        self.admin_contact_username: str | None = os.getenv("ADMIN_CONTACT_USERNAME")
        
        # === ВРЕМЕННАЯ ЗОНА ===
        self.timezone_name: str = os.getenv("TIMEZONE", "Europe/Moscow")
        
        # === ФЛАГИ ФУНКЦИЙ ===
        self.use_telethon: bool = os.getenv("USE_TELETHON", "false").lower() in {"1","true","yes"}
        
        # === НАСТРОЙКИ ПЛАТЕЖЕЙ ===
        self.payment_mode: str = os.getenv("PAYMENT_MODE", "yookassa").lower()  # yookassa | links
        
        # Ссылки для оплаты (если PAYMENT_MODE=links)
        self.payment_link_single: str | None = os.getenv("PAYMENT_LINK_SINGLE")    # Ссылка на 1 отчет
        self.payment_link_pack5: str | None = os.getenv("PAYMENT_LINK_PACK5")      # Ссылка на пакет 5 отчетов
        self.payment_link_pack10: str | None = os.getenv("PAYMENT_LINK_PACK10")    # Ссылка на пакет 10 отчетов
        
        # === ПУБЛИЧНЫЕ URL ===
        self.public_base_url: str = os.getenv("PUBLIC_BASE_URL", "https://t.me/")


# Глобальный экземпляр настроек
settings = Settings()

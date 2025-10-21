# 💳 Настройка платежей для бота

## 🔗 Где вставить ссылки для оплаты

### 1. В файле `.env` (или переменных окружения на сервере):

```env
# Режим оплаты через ссылки
PAYMENT_MODE=links

# Ссылки на оплату (замените на ваши)
PAYMENT_LINK_SINGLE=https://your-payment-system.com/pay/single-report
PAYMENT_LINK_PACK5=https://your-payment-system.com/pay/pack-5-reports  
PAYMENT_LINK_PACK10=https://your-payment-system.com/pay/pack-10-reports
```

### 2. В коде бота (файл `tg_analytics_bot/app/handlers/payment.py`):

Строки 103-107 - здесь настраиваются кнопки оплаты:
```python
if settings.payment_link_single:
    kb.button(text="Купить 1 отчет (99 руб)", url=settings.payment_link_single)
if settings.payment_link_pack5:
    kb.button(text="Пакет 5 отчетов (399 руб)", url=settings.payment_link_pack5)
if settings.payment_link_pack10:
    kb.button(text="Пакет 10 отчетов (699 руб)", url=settings.payment_link_pack10)
```

## 💰 Рекомендуемые платежные системы

### 1. **ЮKassa (YooKassa)** - Рекомендуется
- ✅ Официальная система от Яндекса
- ✅ Поддержка карт, СБП, электронных кошельков
- ✅ Простая интеграция
- ✅ Комиссия: 2.8% + 15₽

**Настройка:**
1. Зарегистрируйтесь на [yookassa.ru](https://yookassa.ru)
2. Получите Shop ID и Secret Key
3. В `.env` добавьте:
```env
PAYMENT_MODE=yookassa
YUKASSA_SHOP_ID=your_shop_id
YUKASSA_SECRET_KEY=your_secret_key
```

### 2. **Robokassa**
- ✅ Популярная в России
- ✅ Много способов оплаты
- ✅ Комиссия: от 1.5%

### 3. **PayPal**
- ✅ Международные платежи
- ✅ Простая настройка
- ❌ Высокие комиссии

### 4. **Собственные ссылки**
- ✅ Полный контроль
- ✅ Нет комиссий
- ❌ Нужна своя система обработки

## 🔧 Настройка автоматической выдачи отчетов

### Вариант 1: Webhook (рекомендуется)
Создайте webhook для автоматической обработки платежей:

```python
# Добавьте в handlers/payment.py
@payment_router.message(Command("webhook"))
async def webhook_handler(message: Message):
    # Обработка уведомлений от платежной системы
    # Автоматическое начисление баланса
    pass
```

### Вариант 2: Периодическая проверка
```python
# Добавьте в services/payment_service.py
async def check_pending_payments():
    """Проверка неоплаченных платежей каждые 5 минут"""
    # Логика проверки и начисления
    pass
```

## 📱 Настройка уведомлений

### Telegram уведомления администратору:
```python
async def notify_admin_payment(user_id: int, amount: float):
    """Уведомление админа о новом платеже"""
    admin_text = f"💰 Новый платеж!\nПользователь: {user_id}\nСумма: {amount} руб"
    # Отправка уведомления всем админам
```

### Email уведомления:
```python
import smtplib
from email.mime.text import MIMEText

async def send_payment_email(user_email: str, amount: float):
    """Отправка email о платеже"""
    # Настройка SMTP и отправка
```

## 🎯 Готовые ссылки для тестирования

### Тестовые ссылки (для разработки):
```env
PAYMENT_LINK_SINGLE=https://test-payment.com/single
PAYMENT_LINK_PACK5=https://test-payment.com/pack5  
PAYMENT_LINK_PACK10=https://test-payment.com/pack10
```

### Продакшн ссылки (замените на реальные):
```env
PAYMENT_LINK_SINGLE=https://your-domain.com/pay/single
PAYMENT_LINK_PACK5=https://your-domain.com/pay/pack5
PAYMENT_LINK_PACK10=https://your-domain.com/pay/pack10
```

## 🚀 Быстрый старт

1. **Выберите платежную систему**
2. **Получите ссылки для оплаты**
3. **Вставьте ссылки в `.env` файл**
4. **Установите `PAYMENT_MODE=links`**
5. **Перезапустите бота**

## ⚠️ Важные моменты

- **Безопасность**: Никогда не храните секретные ключи в коде
- **Тестирование**: Сначала протестируйте на тестовых платежах
- **Логирование**: Ведите логи всех платежей
- **Резервное копирование**: Регулярно сохраняйте базу данных

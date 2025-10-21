# Развертывание Telegram Analytics Bot

Этот документ содержит инструкции по развертыванию бота на различных бесплатных платформах.

## 🚀 Варианты развертывания

### 1. Railway (Рекомендуется)

Railway предоставляет бесплатный план с 500 часами в месяц.

> **💡 Рекомендация:** Если у вас нет Node.js, используйте веб-интерфейс Railway - это проще и не требует установки дополнительного ПО.

#### Шаги развертывания:

1. **Создайте аккаунт на [Railway](https://railway.app)**
2. **Подключите GitHub репозиторий:**
   - Нажмите "New Project"
   - Выберите один из вариантов:
     - "Deploy from GitHub repo" 
     - "Import from GitHub"
     - "Connect GitHub repo"
     - Или просто "New Project" и затем "Connect GitHub"
   - Авторизуйтесь через GitHub если нужно
   - Выберите ваш репозиторий

3. **Настройте переменные окружения:**
   - Перейдите в Settings → Variables
   - Добавьте все необходимые переменные из `env.example`

4. **Деплой:**
   - Railway автоматически определит Dockerfile и развернет бота
   - Бот будет работать 24/7 в рамках бесплатного плана

> **✅ Готово!** Если вы используете веб-интерфейс, это все что нужно. Railway автоматически развернет ваш бот.

#### Альтернативный способ через Railway CLI:

**Способ 1: Установка через npm (если Node.js установлен):**
```bash
npm install -g @railway/cli
```

**Способ 2: Установка через PowerShell (Windows):**
```powershell
iwr https://railway.app/install.ps1 -useb | iex
```

**Способ 3: Установка через curl (если доступен):**
```bash
curl -fsSL https://railway.app/install.sh | sh
```

**После установки CLI:**

1. **Войдите в аккаунт:**
   ```bash
   railway login
   ```

2. **Создайте проект:**
   ```bash
   railway init
   ```

3. **Настройте переменные окружения:**
   ```bash
   railway variables set BOT_TOKEN=your_bot_token_here
   railway variables set ADMIN_IDS=123456789,987654321
   # ... добавьте остальные переменные
   ```

4. **Деплой:**
   ```bash
   railway up
   ```

#### Переменные окружения для Railway:
```
BOT_TOKEN=your_bot_token_here
ADMIN_IDS=123456789,987654321
ADMIN_CONTACT_USERNAME=your_username
TIMEZONE=Europe/Moscow
USE_TELETHON=false
PAYMENT_MODE=yookassa
YUKASSA_SHOP_ID=your_shop_id
YUKASSA_SECRET_KEY=your_secret_key
```

### 2. Heroku

Heroku предоставляет бесплатный план с ограничениями (сон каждые 30 минут).

#### Шаги развертывания:

1. **Установите Heroku CLI**
2. **Войдите в аккаунт:**
   ```bash
   heroku login
   ```

3. **Создайте приложение:**
   ```bash
   heroku create your-bot-name
   ```

4. **Настройте переменные окружения:**
   ```bash
   heroku config:set BOT_TOKEN=your_bot_token_here
   heroku config:set ADMIN_IDS=123456789,987654321
   heroku config:set ADMIN_CONTACT_USERNAME=your_username
   # ... добавьте остальные переменные
   ```

5. **Деплой:**
   ```bash
   git push heroku main
   ```

### 3. Render

Render предоставляет бесплатный план с ограничениями.

#### Шаги развертывания:

1. **Создайте аккаунт на [Render](https://render.com)**
2. **Создайте новый Web Service:**
   - Подключите GitHub репозиторий
   - Выберите "Docker" как Environment
3. **Настройте переменные окружения в панели управления**
4. **Деплой автоматически запустится**

### 4. Fly.io

Fly.io предоставляет бесплатный план с ограничениями.

#### Шаги развертывания:

1. **Установите flyctl:**
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```

2. **Войдите в аккаунт:**
   ```bash
   fly auth login
   ```

3. **Создайте приложение:**
   ```bash
   fly launch
   ```

4. **Настройте переменные окружения:**
   ```bash
   fly secrets set BOT_TOKEN=your_bot_token_here
   fly secrets set ADMIN_IDS=123456789,987654321
   # ... добавьте остальные переменные
   ```

5. **Деплой:**
   ```bash
   fly deploy
   ```

## 🔧 Локальное тестирование

Перед развертыванием протестируйте бота локально:

1. **Создайте файл `.env` на основе `env.example`**
2. **Запустите через Docker Compose:**
   ```bash
   docker-compose up --build
   ```

## 📋 Необходимые переменные окружения

### Обязательные:
- `BOT_TOKEN` - токен бота от @BotFather
- `ADMIN_IDS` - ID администраторов (через запятую)

### Опциональные:
- `API_ID` и `API_HASH` - для работы с Telethon
- `USE_TELETHON` - включить реальный парсинг данных
- `ADMIN_CONTACT_USERNAME` - username администратора
- `TIMEZONE` - часовой пояс (по умолчанию: Europe/Moscow)
- `PAYMENT_MODE` - режим оплаты (yookassa/links)
- `YUKASSA_SHOP_ID` и `YUKASSA_SECRET_KEY` - для YooKassa
- `PAYMENT_LINK_*` - ссылки для оплаты (если PAYMENT_MODE=links)

## 🚨 Важные замечания

1. **База данных:** SQLite файл будет создан автоматически
2. **Сессии Telethon:** Сохраняются в файле `tg_analytics_bot_session.session`
3. **Логи:** Проверяйте логи в панели управления платформы
4. **Мониторинг:** Настройте уведомления о сбоях

## 🔄 Обновление бота

Для обновления бота:
1. Внесите изменения в код
2. Зафиксируйте изменения в Git
3. Платформа автоматически пересоберет и перезапустит бота

## 🆘 Решение проблем

### Бот не запускается:
- Проверьте все обязательные переменные окружения
- Убедитесь, что токен бота корректный
- Проверьте логи в панели управления

### Ошибки с базой данных:
- Убедитесь, что у приложения есть права на запись
- Проверьте, что файл базы данных не заблокирован

### Проблемы с Telethon:
- Убедитесь, что API_ID и API_HASH корректные
- Проверьте, что сессия не истекла

# Shazoo News Digest

Периодически читает Atom-ленту Shazoo, сохраняет статьи в SQLite и отправляет в Telegram сводку только для новых статей.

## Требования

- Python 3.10 или новее
- Telegram-бот и ID чата, в который бот может отправлять сообщения

## Установка и запуск

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Заполните `TELEGRAM_BOT_TOKEN` и `TELEGRAM_CHAT_ID` в `.env`, затем запустите из корня проекта:

```powershell
python -m app.main
```

При первом успешном чтении текущие записи ленты сохраняются как уже известные и не рассылаются архивом. Далее бот отправляет только новые статьи. База и состояние доставки хранятся в `data/shazoo.db`.

## Настройки

| Переменная | Назначение | Значение по умолчанию |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | Токен Telegram-бота | Обязательная |
| `TELEGRAM_CHAT_ID` | ID чата-получателя | Обязательная |
| `FEED_URL` | URL Atom/RSS-ленты | `https://shazoo.ru/feed/rss` |
| `UPDATE_INTERVAL_MINUTES` | Интервал проверки в минутах | `120` |
| `DATABASE_PATH` | Путь к файлу SQLite | `data/shazoo.db` |
| `TIMEZONE_OFFSET` | Локальное смещение времени | `+05:00` |

Локальное время проекта — UTC+05:00. Даты публикации в ленте сохраняются как UTC, а в сообщениях отображаются с учётом `TIMEZONE_OFFSET`. Укажите смещение в формате `±HH:MM`.

Не добавляйте `.env` с секретным токеном в систему контроля версий.

## Проверки

```powershell
python -m pytest
```

Тесты покрывают разбор Atom, очистку краткого текста, первичную синхронизацию SQLite, дедупликацию и форматирование сводки.

Инструкции по развёртыванию на Linux через systemd или Docker Compose находятся в [SERVER_DEPLOYMENT.md](SERVER_DEPLOYMENT.md).

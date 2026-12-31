# Развёртывание Shazoo News Digest на Linux-сервере

Ниже приведены два способа запуска на Ubuntu/Debian: как служба `systemd` или в Docker Compose. Выберите один способ и не запускайте оба одновременно: два экземпляра могут конкурировать за рассылку одних и тех же новостей.

## Требования

- Ubuntu/Debian с `systemd` и правами `sudo`.
- Python 3.10 или новее.
- Доступ сервера к Shazoo и Telegram по HTTPS (исходящие подключения).
- Токен Telegram-бота и ID чата-получателя.

Приложению не нужен открытый входящий порт. Локальное время публикаций задаётся приложением через `TIMEZONE_OFFSET` и не зависит от часового пояса сервера.

## Вариант 1: запуск через systemd

Для этого способа Docker не нужен.

### 1. Установите Python

```bash
sudo apt update
sudo apt install -y python3 python3-venv
python3 --version
```

Продолжайте, только если версия Python — 3.10 или новее.

### 2. Создайте пользователя и разместите проект

Создайте отдельного системного пользователя:

```bash
sudo useradd --system --user-group \
  --home-dir /opt/shazoo-parser \
  --create-home \
  --shell /usr/sbin/nologin \
  shazoo
```

Скопируйте файлы проекта в `/opt/shazoo-parser`. Например, загрузите их с компьютера через `scp` или клонируйте репозиторий. Не переносите Windows-папку `.venv`; виртуальное окружение будет создано на сервере. Реальный `.env` безопаснее создать прямо на сервере, а не передавать вместе с исходниками.

Передайте файлы пользователю службы:

```bash
sudo chown -R shazoo:shazoo /opt/shazoo-parser
```

### 3. Создайте виртуальное окружение и установите зависимости

```bash
sudo -u shazoo python3 -m venv /opt/shazoo-parser/.venv
sudo -u shazoo /opt/shazoo-parser/.venv/bin/pip install \
  -r /opt/shazoo-parser/requirements.txt
sudo -u shazoo mkdir -p /opt/shazoo-parser/data
```

### 4. Настройте переменные окружения

Создайте файл `/opt/shazoo-parser/.env`, используя [.env.example](.env.example) как образец. Например:

```dotenv
TELEGRAM_BOT_TOKEN=ваш_токен
TELEGRAM_CHAT_ID=ваш_chat_id
FEED_URL=https://shazoo.ru/feed/rss
UPDATE_INTERVAL_MINUTES=120
DATABASE_PATH=/opt/shazoo-parser/data/shazoo.db
TIMEZONE_OFFSET=+05:00
```

Укажите свои токен и ID чата. Ограничьте доступ к файлу:

```bash
sudo chown shazoo:shazoo /opt/shazoo-parser/.env
sudo chmod 600 /opt/shazoo-parser/.env
```

Не добавляйте `.env` в репозиторий и не вставляйте токен в unit-файл службы.

### 5. Создайте службу systemd

Создайте `/etc/systemd/system/shazoo-parser.service`:

```bash
sudo nano /etc/systemd/system/shazoo-parser.service
```

Вставьте:

```ini
[Unit]
Description=Shazoo Telegram News Digest
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
User=shazoo
Group=shazoo
WorkingDirectory=/opt/shazoo-parser
ExecStart=/opt/shazoo-parser/.venv/bin/python -m app.main
Restart=on-failure
RestartSec=30
UMask=0077

[Install]
WantedBy=multi-user.target
```

`WorkingDirectory` нужен, чтобы приложение загрузило `.env` из папки проекта.

Загрузите unit-файл и включите службу:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now shazoo-parser
```

`enable` настроит запуск службы при старте сервера, а `--now` запустит её сразу.

### 6. Проверьте работу

Проверить состояние:

```bash
sudo systemctl status shazoo-parser
```

Просматривать журнал в реальном времени:

```bash
sudo journalctl -u shazoo-parser -f
```

Остановить, запустить или перезапустить службу:

```bash
sudo systemctl stop shazoo-parser
sudo systemctl start shazoo-parser
sudo systemctl restart shazoo-parser
```

Первый успешный запуск сохраняет записи из текущей ленты как уже известные и не рассылает старые новости. После этого приложение проверяет ленту с интервалом из `UPDATE_INTERVAL_MINUTES`. Если обязательная настройка отсутствует или неверна, служба завершится; исправьте `.env` и выполните `sudo systemctl restart shazoo-parser`.

### Обновление проекта

1. Остановите службу: `sudo systemctl stop shazoo-parser`.
2. Обновите файлы приложения в `/opt/shazoo-parser`, не заменяя `.env`, `.venv` и каталог `data`.
3. Если изменился `requirements.txt`, обновите зависимости:

   ```bash
   sudo -u shazoo /opt/shazoo-parser/.venv/bin/pip install \
     -r /opt/shazoo-parser/requirements.txt
   ```

4. Убедитесь, что файлы принадлежат `shazoo:shazoo`, затем запустите службу:

   ```bash
   sudo chown -R shazoo:shazoo /opt/shazoo-parser
   sudo systemctl start shazoo-parser
   ```

5. Проверьте состояние и журнал.

### Резервное копирование базы

База `/opt/shazoo-parser/data/shazoo.db` хранит уже известные и отправленные статьи. Не удаляйте её при обновлении: после потери базы приложение воспримет текущую ленту как первоначальную и не отправит эти статьи.

Для простой копии остановите службу на время копирования:

```bash
sudo systemctl stop shazoo-parser
sudo cp /opt/shazoo-parser/data/shazoo.db /var/backups/shazoo-$(date +%F-%H%M%S).db
sudo systemctl start shazoo-parser
```

Храните резервные копии в защищённом месте и удаляйте старые копии согласно выбранному сроку хранения.

### Устранение неполадок

- `status` показывает `failed` — проверьте `sudo journalctl -u shazoo-parser -n 100 --no-pager`.
- Ошибка конфигурации — проверьте имя переменной, значения в `.env` и права `600`.
- Ошибка доступа к SQLite — проверьте, что каталог `data` принадлежит `shazoo` и `DATABASE_PATH` указывает внутрь `/opt/shazoo-parser/data`.
- Служба не находит `app.main` или `.env` — проверьте расположение файлов и значения `WorkingDirectory` и `ExecStart` в unit-файле.
- Нет исходящего доступа к Telegram или Shazoo — проверьте сетевое подключение сервера и повторите попытку после восстановления сети.

## Вариант 2: запуск через Docker Compose

Этот вариант не требует установки Python и виртуального окружения на сервере. Образ запускает приложение от непривилегированного пользователя, а SQLite хранится в постоянном Docker volume. Входящие порты не открываются.

### 1. Установите Docker

Установите Docker Engine вместе с Compose plugin по официальной инструкции для вашего дистрибутива:
[Docker Engine installation](https://docs.docker.com/engine/install/).

Убедитесь, что доступны обе команды:

```bash
docker --version
docker compose version
```

Для выполнения команд без `sudo` пользователь должен быть добавлен в группу `docker`. Учтите, что членство в этой группе предоставляет практически root-доступ к серверу. Если не хотите его выдавать, используйте `sudo docker compose ...`.

### 2. Разместите проект и настройте `.env`

Скопируйте проект на сервер, например в `/opt/shazoo-parser`. В каталоге должны находиться `Dockerfile`, `docker-compose.yml`, папка `app/` и `.env.example`. Не копируйте секретный `.env` из публичного репозитория и не включайте его в образ.

Создайте настройки и задайте права:

```bash
cd /opt/shazoo-parser
cp .env.example .env
nano .env
chmod 600 .env
```

В `.env` укажите токен и ID чата. Остальные значения можно оставить такими:

```dotenv
TELEGRAM_BOT_TOKEN=ваш_токен
TELEGRAM_CHAT_ID=ваш_chat_id
FEED_URL=https://shazoo.ru/feed/rss
UPDATE_INTERVAL_MINUTES=120
DATABASE_PATH=data/shazoo.db
TIMEZONE_OFFSET=+05:00
```

Compose задаёт контейнеру путь к базе `/app/data/shazoo.db` и сохраняет её в named volume `shazoo_data`. Не удаляйте этот volume при обновлении или остановке контейнера.

### 3. Соберите образ и запустите приложение

Из каталога проекта выполните:

```bash
docker compose up -d --build
```

Проверить состояние контейнера:

```bash
docker compose ps
```

Смотреть журнал:

```bash
docker compose logs -f shazoo-parser
```

Первый успешный запуск сохраняет текущие записи ленты как уже известные и не рассылает старые новости. После этого приложение проверяет ленту с интервалом `UPDATE_INTERVAL_MINUTES`.

### Управление и обновление

```bash
docker compose stop
docker compose start
docker compose restart
```

Чтобы применить изменения `.env`, пересобрать приложение или обновить исходники:

```bash
docker compose down
# Обновите файлы проекта, не заменяя .env.
docker compose up -d --build
```

Обычная команда `docker compose down` удаляет контейнеры, но не named volume. **Не добавляйте `--volumes` / `-v`**: это удалит базу и историю дедупликации. После потери базы приложение примет текущую ленту за исходный архив.

### Резервное копирование базы Docker

Остановите контейнер, скопируйте SQLite-файл из остановленного контейнера, затем запустите его снова:

```bash
docker compose stop shazoo-parser
mkdir -p backups
container_id=$(docker compose ps -aq shazoo-parser)
docker cp "$container_id":/app/data/shazoo.db \
  "./backups/shazoo-$(date +%F-%H%M%S).db"
docker compose start shazoo-parser
```

Храните резервные копии в защищённом месте. При восстановлении используйте копию только при остановленном контейнере и сохраните владельца и доступность файла для пользователя контейнера.

### Устранение неполадок Docker

- Сборка или запуск не проходят — проверьте `docker compose logs shazoo-parser` и вывод `docker compose ps`.
- Ошибка конфигурации — проверьте `.env`, особенно токен, ID чата и положительный целый интервал.
- Контейнер постоянно перезапускается — изучите журнал: `docker compose logs --tail=100 shazoo-parser`.
- После обновления не исчезает старая версия — запускайте `docker compose up -d --build`.
- Для этого способа не запускайте одновременно systemd-службу `shazoo-parser`.

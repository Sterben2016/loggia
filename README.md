# Loggia — Telegram-бот записи в салон красоты

Стек: Python 3.11+, aiogram 3, SQLAlchemy (async) + PostgreSQL, деплой на Render + UptimeRobot.

## Возможности

**Клиентская часть**
- Регистрация (имя + номер телефона через кнопку "Отправить контакт")
- Запись: мастер → услуга → дата → время (свободные слоты считаются автоматически с учётом занятости мастера)
- «Мои записи» — список своих записей с отменой
- «О салоне» / «Контакты»

**Админка** (доступна пользователям из `ADMIN_IDS`)
- Записи на сегодня / все активные записи, с отменой в один клик
- Управление расписанием: пометить конкретный день конкретного мастера выходным (и снять пометку)
- Статистика (кол-во клиентов, записей)
- При отмене записи клиенту и админу автоматически приходит уведомление

Мастера и услуги на старте **захардкожены** в `config.py` — редактируются прямо там (без БД), список выходных дней и все бронирования уже хранятся в PostgreSQL.

---

## 1. Структура проекта

```
loggia_bot/
├── bot.py                  # точка входа
├── config.py                # мастера, услуги, настройки, ADMIN_IDS
├── requirements.txt
├── Procfile                  # для Render
├── render.yaml                # опционально — деплой одной кнопкой
├── .env.example
├── database/
│   ├── engine.py             # подключение к БД
│   ├── models.py             # User, Booking, DayOff
│   └── requests.py           # все запросы к БД
├── keyboards/
│   ├── client_kb.py
│   └── admin_kb.py
├── states/
│   └── states.py
├── handlers/
│   ├── common.py             # /start, меню, инфо
│   ├── client.py             # регистрация + запись + "мои записи"
│   └── admin.py               # админка
└── utils/
    ├── slots.py               # расчёт свободного времени
    └── filters.py             # IsAdmin
```

---

## 2. Как получить токен бота

1. Напишите [@BotFather](https://t.me/BotFather) в Telegram.
2. `/newbot` → укажите имя и username (должен заканчиваться на `bot`).
3. Скопируйте токен вида `123456789:AAExample...` — это `BOT_TOKEN`.
4. Узнайте свой Telegram ID через [@userinfobot](https://t.me/userinfobot) — это будет `ADMIN_IDS` (через запятую, если админов несколько).

---

## 3. Локальный запуск (проверить перед деплоем)

```bash
cd loggia_bot
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# впишите в .env свой BOT_TOKEN и ADMIN_IDS
# DATABASE_URL можно не указывать — тогда локально создастся SQLite-файл

# для .env нужен python-dotenv — либо экспортируйте переменные вручную:
export BOT_TOKEN=ваш_токен
export ADMIN_IDS=ваш_id

python bot.py
```

Бот запустится с polling и локальным `loggia_local.db` (SQLite), если `DATABASE_URL` не задан.

---

## 4. Деплой на Render + PostgreSQL

### Шаг 1 — выложите код в Git
```bash
cd loggia_bot
git init
git add .
git commit -m "Loggia bot: первая версия"
git branch -M main
git remote add origin <ссылка на ваш пустой репозиторий на GitHub>
git push -u origin main
```

### Шаг 2 — создайте базу PostgreSQL на Render
1. В Render Dashboard → **New** → **PostgreSQL**.
2. Название, например `loggia-db`, план **Free**.
3. После создания скопируйте **Internal Database URL** (понадобится автоматически, если используете `render.yaml`, либо вручную — см. ниже).

### Шаг 3 — создайте Web Service
1. Render Dashboard → **New** → **Web Service** → выберите ваш репозиторий.
2. Runtime: **Python 3**.
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `python bot.py`
5. Plan: **Free**.
6. В разделе **Environment** добавьте переменные:
   - `BOT_TOKEN` = токен от BotFather
   - `ADMIN_IDS` = ваш Telegram ID (через запятую, если их несколько)
   - `DATABASE_URL` = Internal Database URL из шага 2 (начинается с `postgresql://...`)
7. Нажмите **Create Web Service** — начнётся деплой.

> Если хотите завести и БД, и сервис одной командой — используйте файл `render.yaml` (Render Dashboard → **Blueprints** → указать репозиторий). Он сам создаст `loggia-db` и подставит `DATABASE_URL`, вам останется вписать только `BOT_TOKEN` и `ADMIN_IDS` в Environment.

### Шаг 4 — не даём боту "засыпать" (UptimeRobot)
Бесплатный план Render "усыпляет" веб-сервис после ~15 минут без HTTP-запросов. В `bot.py` уже поднят маленький HTTP-сервер с эндпоинтом `/health`, который отвечает "Loggia bot is running ✅".

1. Скопируйте публичный URL вашего сервиса из Render, например:
   `https://loggia-bot.onrender.com`
2. Зарегистрируйтесь на [uptimerobot.com](https://uptimerobot.com) (бесплатно).
3. **Add New Monitor** → тип **HTTP(s)** → URL: `https://loggia-bot.onrender.com/health` → интервал проверки **5 минут**.
4. Сохраните — теперь UptimeRobot будет пинговать бота каждые 5 минут, и он не будет "засыпать".

---

## 5. Как редактировать мастеров и услуги

Откройте `config.py`, там два списка:

```python
SERVICES = [
    Service(1, "Маникюр классический", 60, 500),   # id, название, минуты, цена
    ...
]

MASTERS = [
    Master(1, "Анна", "Мастер маникюра и педикюра", [1, 2, 3], [0, 1, 2, 3, 4, 5]),
    # id, имя, специализация, [id услуг которые делает], [рабочие дни недели: 0=Пн...6=Вс]
    ...
]
```

После изменения — закоммитьте и запушьте в Git, Render передеплоит бот автоматически.

---

## 6. Частые вопросы

**Как изменить рабочие часы салона?**
В `config.py`: `WORK_START_HOUR`, `WORK_END_HOUR`, `SLOT_STEP_MINUTES` (шаг сетки времени).

**Как добавить ещё одного админа?**
Добавьте его Telegram ID через запятую в переменную `ADMIN_IDS` на Render (Environment → Save → сервис перезапустится).

**Клиент отменил запись — я узнаю?**
Да, всем ID из `ADMIN_IDS` придёт уведомление.

**Можно ли добавлять мастеров без правки кода?**
В этой версии — нет, специально сделали так по вашему запросу (проще и без риска сломать бота через интерфейс). Если позже понадобится — легко добавить экран "Управление мастерами" в админку.

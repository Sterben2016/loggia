import os


def _parse_admin_ids(raw: str):
    ids = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    return ids


BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = _parse_admin_ids(os.getenv("ADMIN_IDS", ""))
PORT = int(os.getenv("PORT", "10000"))

SALON_NAME = "Loggia"
SALON_ADDRESS = "уточняется у администратора"
SALON_PHONE = "+380 00 000 00 00"

WORK_START_HOUR = 10
WORK_END_HOUR = 19
SLOT_STEP_MINUTES = 60
BOOKING_DAYS_AHEAD = 14
SALON_WORK_HOURS = f"{WORK_START_HOUR}:00 — {WORK_END_HOUR}:00, ежедневно"


class Service:
    def __init__(self, id, name, duration_min, price):
        self.id = id
        self.name = name
        self.duration_min = duration_min
        self.price = price


class Master:
    def __init__(self, id, name, specialization, services, work_days):
        self.id = id
        self.name = name
        self.specialization = specialization
        self.services = services      # список id услуг, которые делает мастер
        self.work_days = work_days    # 0=Пн ... 6=Вс


# ================= РЕДАКТИРУЙТЕ СПИСОК УСЛУГ ЗДЕСЬ =================
SERVICES = [
    Service(1, "Маникюр классический", 60, 500),
    Service(2, "Маникюр аппаратный", 90, 700),
    Service(3, "Педикюр", 90, 800),
    Service(4, "Чистка лица", 60, 900),
    Service(5, "Пилинг лица", 45, 700),
    Service(6, "Окрашивание волос", 120, 1500),
    Service(7, "Женская стрижка", 60, 600),
    Service(8, "Укладка", 45, 500),
]

# ================= РЕДАКТИРУЙТЕ СПИСОК МАСТЕРОВ ЗДЕСЬ =================
# work_days: 0=Пн, 1=Вт, 2=Ср, 3=Чт, 4=Пт, 5=Сб, 6=Вс
MASTERS = [
    Master(1, "Анна", "Мастер маникюра и педикюра", [1, 2, 3], [0, 1, 2, 3, 4, 5]),
    Master(2, "Ольга", "Косметолог", [4, 5], [0, 1, 2, 3, 4]),
    Master(3, "Виктория", "Парикмахер-стилист", [6, 7, 8], [1, 2, 3, 4, 5]),
]


def get_service(service_id: int):
    return next((s for s in SERVICES if s.id == service_id), None)


def get_master(master_id: int):
    return next((m for m in MASTERS if m.id == master_id), None)

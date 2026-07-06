from datetime import datetime, timedelta, date as date_cls, time as time_cls

from config import (
    WORK_START_HOUR, WORK_END_HOUR, SLOT_STEP_MINUTES, BOOKING_DAYS_AHEAD,
    get_master, get_service,
)
from database.requests import get_master_bookings_for_date, is_day_off


WEEKDAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
MONTH_NAMES = [
    "янв", "фев", "мар", "апр", "май", "июн",
    "июл", "авг", "сен", "окт", "ноя", "дек",
]


def format_date_human(d: date_cls) -> str:
    return f"{d.day} {MONTH_NAMES[d.month - 1]} ({WEEKDAY_NAMES[d.weekday()]})"


async def get_available_dates(master_id: int):
    """Даты, когда мастер работает и это не отмечено как выходной."""
    master = get_master(master_id)
    dates = []
    today = datetime.now().date()
    for i in range(BOOKING_DAYS_AHEAD):
        d = today + timedelta(days=i)
        if d.weekday() not in master.work_days:
            continue
        if await is_day_off(master_id, d):
            continue
        dates.append(d)
    return dates


async def get_free_slots(master_id: int, service, target_date: date_cls):
    existing = await get_master_bookings_for_date(master_id, target_date)
    busy = []
    for b in existing:
        b_service = get_service(b.service_id)
        duration = b_service.duration_min if b_service else SLOT_STEP_MINUTES
        busy.append((b.time, duration))

    slots = []
    start_dt = datetime.combine(target_date, time_cls(WORK_START_HOUR, 0))
    end_dt = datetime.combine(target_date, time_cls(WORK_END_HOUR, 0))
    step = timedelta(minutes=SLOT_STEP_MINUTES)
    now = datetime.now()

    cur = start_dt
    while cur + timedelta(minutes=service.duration_min) <= end_dt:
        slot_start = cur
        slot_end = cur + timedelta(minutes=service.duration_min)

        if target_date == now.date() and slot_start <= now:
            cur += step
            continue

        overlap = False
        for b_time_str, b_duration in busy:
            b_start = datetime.combine(target_date, datetime.strptime(b_time_str, "%H:%M").time())
            b_end = b_start + timedelta(minutes=b_duration)
            if slot_start < b_end and b_start < slot_end:
                overlap = True
                break

        if not overlap:
            slots.append(slot_start.strftime("%H:%M"))

        cur += step

    return slots

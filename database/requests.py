from datetime import date as date_cls

from sqlalchemy import select, and_

from database.engine import async_session
from database.models import User, Booking, DayOff


# ---------------- Пользователи ----------------

async def get_user(telegram_id: int):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.telegram_id == telegram_id))
        return result.scalar_one_or_none()


async def create_user(telegram_id: int, full_name: str, phone: str):
    async with async_session() as session:
        user = User(telegram_id=telegram_id, full_name=full_name, phone=phone)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


# ---------------- Записи ----------------

async def get_master_bookings_for_date(master_id: int, target_date: date_cls):
    async with async_session() as session:
        result = await session.execute(
            select(Booking).where(
                and_(
                    Booking.master_id == master_id,
                    Booking.date == target_date,
                    Booking.status == "active",
                )
            )
        )
        return result.scalars().all()


async def create_booking(telegram_id, client_name, client_phone, master_id, service_id, target_date, time_str):
    async with async_session() as session:
        booking = Booking(
            telegram_id=telegram_id,
            client_name=client_name,
            client_phone=client_phone,
            master_id=master_id,
            service_id=service_id,
            date=target_date,
            time=time_str,
            status="active",
        )
        session.add(booking)
        await session.commit()
        await session.refresh(booking)
        return booking


async def get_user_active_bookings(telegram_id: int):
    async with async_session() as session:
        result = await session.execute(
            select(Booking)
            .where(and_(Booking.telegram_id == telegram_id, Booking.status == "active"))
            .order_by(Booking.date, Booking.time)
        )
        return result.scalars().all()


async def get_booking_by_id(booking_id: int):
    async with async_session() as session:
        result = await session.execute(select(Booking).where(Booking.id == booking_id))
        return result.scalar_one_or_none()


async def cancel_booking(booking_id: int):
    async with async_session() as session:
        result = await session.execute(select(Booking).where(Booking.id == booking_id))
        booking = result.scalar_one_or_none()
        if booking:
            booking.status = "cancelled"
            await session.commit()
        return booking


async def get_bookings_for_date(target_date: date_cls):
    async with async_session() as session:
        result = await session.execute(
            select(Booking)
            .where(and_(Booking.date == target_date, Booking.status == "active"))
            .order_by(Booking.time)
        )
        return result.scalars().all()


async def get_all_active_bookings():
    async with async_session() as session:
        result = await session.execute(
            select(Booking)
            .where(Booking.status == "active")
            .order_by(Booking.date, Booking.time)
        )
        return result.scalars().all()


async def count_stats():
    async with async_session() as session:
        total = (await session.execute(select(Booking))).scalars().all()
        active = (await session.execute(select(Booking).where(Booking.status == "active"))).scalars().all()
        users = (await session.execute(select(User))).scalars().all()
        return {
            "total_bookings": len(total),
            "active_bookings": len(active),
            "total_users": len(users),
        }


# ---------------- Выходные дни мастеров ----------------

async def is_day_off(master_id: int, target_date: date_cls) -> bool:
    async with async_session() as session:
        result = await session.execute(
            select(DayOff).where(and_(DayOff.master_id == master_id, DayOff.date == target_date))
        )
        return result.scalar_one_or_none() is not None


async def get_days_off_for_master(master_id: int):
    async with async_session() as session:
        result = await session.execute(select(DayOff).where(DayOff.master_id == master_id))
        return {row.date for row in result.scalars().all()}


async def toggle_day_off(master_id: int, target_date: date_cls) -> bool:
    """Возвращает True, если день теперь выходной, False — если снова открыт."""
    async with async_session() as session:
        result = await session.execute(
            select(DayOff).where(and_(DayOff.master_id == master_id, DayOff.date == target_date))
        )
        existing = result.scalar_one_or_none()
        if existing:
            await session.delete(existing)
            await session.commit()
            return False
        session.add(DayOff(master_id=master_id, date=target_date))
        await session.commit()
        return True

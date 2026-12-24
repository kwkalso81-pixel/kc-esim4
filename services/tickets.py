from sqlalchemy import select
from sqlalchemy.orm import selectinload
from database import SessionLocal
from models import Ticket, TicketPhoto, UserState

async def set_state(user_id: int, state: str, operator=None, message=None):
    async with SessionLocal() as db:
        row = await db.get(UserState, user_id)
        if row is None:
            row = UserState(user_id=user_id, state=state)
            db.add(row)
        row.state, row.operator, row.message = state, operator, message
        await db.commit()

async def get_state(user_id: int):
    async with SessionLocal() as db:
        row = await db.get(UserState, user_id)
        return row

async def create_ticket(user, operator, message, photo_ids):
    async with SessionLocal() as db:
        ticket = Ticket(user_id=user.id, username=user.username, operator=operator, message=message)
        db.add(ticket)
        await db.flush()
        for file_id in photo_ids:
            db.add(TicketPhoto(ticket_id=ticket.id, file_id=file_id))
        await db.commit()
        await db.refresh(ticket)
        return ticket.id

async def list_tickets(status=None, limit=10, offset=0):
    async with SessionLocal() as db:
        q = select(Ticket).options(selectinload(Ticket.photos)).order_by(Ticket.created_at.desc())
        if status:
            q = q.where(Ticket.status == status)
        result = await db.execute(q.limit(limit).offset(offset))
        return result.scalars().all()

async def get_ticket(ticket_id):
    async with SessionLocal() as db:
        result = await db.execute(
            select(Ticket).options(selectinload(Ticket.photos)).where(Ticket.id == ticket_id)
        )
        return result.scalar_one_or_none()

async def user_tickets(user_id, limit=10):
    async with SessionLocal() as db:
        result = await db.execute(
            select(Ticket).where(Ticket.user_id == user_id).order_by(Ticket.created_at.desc()).limit(limit)
        )
        return result.scalars().all()

async def change_status(ticket_id, status):
    async with SessionLocal() as db:
        row = await db.get(Ticket, ticket_id)
        if row:
            row.status = status
            await db.commit()
            return row.user_id
        return None

async def all_tickets():
    return await list_tickets(status=None, limit=10000)

import csv, io
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, BufferedInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import settings
from keyboards import admin_menu, admin_ticket, STATUSES
from services.tickets import list_tickets, get_ticket, change_status, all_tickets

router = Router()

def is_admin(user_id): return user_id == settings.admin_id

class AdminReply(StatesGroup):
    waiting = State()

@router.message(F.text == "/admin")
async def admin_start(message: Message):
    if not is_admin(message.from_user.id): return
    await message.answer("Административная панель:", reply_markup=admin_menu())

@router.callback_query(F.data.startswith("admin:"))
async def admin_actions(call: CallbackQuery, state: FSMContext, bot):
    if not is_admin(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True); return
    parts = call.data.split(":")
    if parts[1] == "list":
        status = parts[2]
        rows = await list_tickets(status=status)
        if not rows:
            await call.message.edit_text(f"Заявок со статусом «{STATUSES.get(status,status)}» нет.", reply_markup=admin_menu())
        else:
            text = "\n".join(f"#{t.id} · {t.operator} · user {t.user_id}" for t in rows)
            # Inline buttons are kept compact and paginated by the latest ten entries.
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=f"Открыть #{t.id}", callback_data=f"admin:open:{t.id}:{status}")]
                for t in rows
            ] + [[InlineKeyboardButton(text="⬅️ Панель", callback_data="admin:panel")]])
            await call.message.edit_text(text, reply_markup=kb)
    elif parts[1] == "panel":
        await call.message.edit_text("Административная панель:", reply_markup=admin_menu())
    elif parts[1] == "open":
        ticket_id, status = int(parts[2]), parts[3]
        t = await get_ticket(ticket_id)
        if not t:
            await call.answer("Заявка не найдена", show_alert=True); return
        text = (f"Заявка #{t.id}\nОператор: {t.operator}\nСтатус: {STATUSES.get(t.status,t.status)}\n"
                f"Клиент: {t.user_id} (@{t.username or 'нет'})\nСоздана: {t.created_at}\n\n{t.message}")
        await call.message.edit_text(text, reply_markup=admin_ticket(t.id, status))
        for p in t.photos:
            await bot.send_photo(call.from_user.id, p.file_id, caption=f"Фото заявки #{t.id}")
    elif parts[1] == "status":
        ticket_id, status = int(parts[2]), parts[3]
        user_id = await change_status(ticket_id, status)
        if user_id:
            try: await bot.send_message(user_id, f"Статус вашей заявки #{ticket_id}: {STATUSES[status]}.")
            except Exception: pass
        await call.answer("Статус обновлён")
        t = await get_ticket(ticket_id)
        await call.message.edit_text(f"Заявка #{ticket_id}\nСтатус: {STATUSES[status]}\n\n{t.message}",
                                      reply_markup=admin_ticket(ticket_id, status))
    elif parts[1] == "reply":
        ticket_id = int(parts[2])
        await state.update_data(reply_ticket=ticket_id)
        await state.set_state(AdminReply.waiting)
        await call.message.edit_text(f"Отправьте следующим сообщением ответ для заявки #{ticket_id}.")
    elif parts[1] == "csv":
        rows = await all_tickets()
        buff = io.StringIO()
        writer = csv.writer(buff)
        writer.writerow(["id","user_id","username","operator","message","status","created_at"])
        for t in rows:
            writer.writerow([t.id,t.user_id,t.username,t.operator,t.message,t.status,t.created_at])
        file = BufferedInputFile(buff.getvalue().encode("utf-8-sig"), filename="tickets.csv")
        await call.message.answer_document(file, caption="Экспорт заявок")
        await call.answer()
    await call.answer()

@router.message(AdminReply.waiting)
async def send_reply(message: Message, state: FSMContext, bot):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    ticket_id = data.get("reply_ticket")
    t = await get_ticket(ticket_id)
    if t:
        try:
            await bot.send_message(t.user_id, f"Ответ администратора по заявке #{ticket_id}:\n\n{message.text or '[вложение]'}")
            await message.answer("Ответ отправлен клиенту.")
        except Exception as e:
            await message.answer(f"Не удалось отправить ответ: {e}")
    await state.clear()

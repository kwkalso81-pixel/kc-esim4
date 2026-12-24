from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from keyboards import main_menu, operator_menu, ticket_compose, back_home, STATUSES
from services.tickets import set_state, get_state, create_ticket, user_tickets

router = Router()

class Compose(StatesGroup):
    content = State()

@router.message(F.text == "/start")
async def start(message: Message, state: FSMContext):
    await state.clear()
    await set_state(message.from_user.id, "idle")
    await message.answer("КЦ | Прием e-SIM\n\nВыберите действие:", reply_markup=main_menu())

@router.callback_query(F.data == "home")
async def home(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await set_state(call.from_user.id, "idle")
    await call.message.edit_text("Главное меню:", reply_markup=main_menu())
    await call.answer()

@router.callback_query(F.data == "new_ticket")
async def new_ticket(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("Выберите оператора:", reply_markup=operator_menu())
    await call.answer()

@router.callback_query(F.data.startswith("operator:"))
async def choose_operator(call: CallbackQuery, state: FSMContext):
    operator = call.data.split(":", 1)[1]
    await state.update_data(operator=operator, text="", photos=[])
    await state.set_state(Compose.content)
    await call.message.edit_text(
        f"Оператор: {operator}\n\nОтправьте описание заявки и при необходимости обычные фото-доказательства. "
        "Не отправляйте QR-коды активации eSIM, коды доступа или секретные данные.\n\n"
        "После отправки текста/фото нажмите «Отправить заявку».",
        reply_markup=ticket_compose()
    )
    await call.answer()

@router.message(Compose.content, F.text)
async def add_text(message: Message, state: FSMContext):
    data = await state.get_data()
    text = (data.get("text", "") + "\n" + message.text).strip()
    await state.update_data(text=text)
    await message.answer("Текст добавлен. Можете отправить ещё текст или обычное фото-доказательство.")

@router.message(Compose.content, F.photo)
async def add_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    photos = data.get("photos", [])
    from config import settings
    if len(photos) >= settings.max_photos_per_ticket:
        await message.answer(f"Лимит: {settings.max_photos_per_ticket} фотографий на заявку.")
        return
    photos.append(message.photo[-1].file_id)
    await state.update_data(photos=photos)
    await message.answer(f"Фото добавлено ({len(photos)}). Не отправляйте QR активации eSIM или секретные данные.")

@router.callback_query(F.data == "submit_ticket", Compose.content)
async def submit_ticket(call: CallbackQuery, state: FSMContext, bot):
    data = await state.get_data()
    text = (data.get("text") or "").strip()
    photos = data.get("photos", [])
    if not text and not photos:
        await call.answer("Добавьте описание или фото.", show_alert=True)
        return
    ticket_id = await create_ticket(call.from_user, data["operator"], text or "(без текстового описания)", photos)
    await state.clear()
    await set_state(call.from_user.id, "idle")
    from config import settings
    try:
        await bot.send_message(settings.admin_id,
            f"Новая заявка #{ticket_id}\nОператор: {data['operator']}\n"
            f"Клиент: {call.from_user.full_name} (@{call.from_user.username or 'нет'})\n"
            f"Telegram ID: {call.from_user.id}\n\n{text or '(без текста)'}")
        for fid in photos:
            await bot.send_photo(settings.admin_id, fid, caption=f"Заявка #{ticket_id}")
    except Exception:
        pass
    await call.message.edit_text(f"Заявка #{ticket_id} отправлена. Статус: Новая.", reply_markup=main_menu())
    await call.answer("Заявка создана")

@router.callback_query(F.data == "my_tickets")
async def my_tickets(call: CallbackQuery):
    rows = await user_tickets(call.from_user.id)
    if not rows:
        body = "У вас пока нет заявок."
    else:
        body = "Ваши заявки:\n\n" + "\n".join(
            f"#{t.id} · {t.operator} · {STATUSES.get(t.status, t.status)}" for t in rows
        )
    await call.message.edit_text(body, reply_markup=back_home())
    await call.answer()

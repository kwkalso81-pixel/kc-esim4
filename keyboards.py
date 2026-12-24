from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

OPERATORS = ("ВТБ", "Газпром", "Альфа")
STATUSES = {"new": "Новая", "active": "В работе", "done": "Завершена", "rejected": "Отклонена"}

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Создать заявку", callback_data="new_ticket")],
        [InlineKeyboardButton(text="📋 Мои заявки", callback_data="my_tickets")],
    ])

def operator_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=name, callback_data=f"operator:{name}")] for name in OPERATORS
    ] + [[InlineKeyboardButton(text="⬅️ Назад", callback_data="home")]])

def ticket_compose():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Отправить заявку", callback_data="submit_ticket")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="new_ticket")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="home")],
    ])

def back_home():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="home")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="home")],
    ])

def admin_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🆕 Новые", callback_data="admin:list:new"),
         InlineKeyboardButton(text="🛠 В работе", callback_data="admin:list:active")],
        [InlineKeyboardButton(text="✅ Завершённые", callback_data="admin:list:done"),
         InlineKeyboardButton(text="⛔ Отклонённые", callback_data="admin:list:rejected")],
        [InlineKeyboardButton(text="📊 CSV-экспорт", callback_data="admin:csv")],
    ])

def admin_ticket(ticket_id: int, status: str):
    rows = [
        [InlineKeyboardButton(text="🛠 В работу", callback_data=f"admin:status:{ticket_id}:active"),
         InlineKeyboardButton(text="✅ Завершить", callback_data=f"admin:status:{ticket_id}:done")],
        [InlineKeyboardButton(text="⛔ Отклонить", callback_data=f"admin:status:{ticket_id}:rejected")],
        [InlineKeyboardButton(text="💬 Ответить", callback_data=f"admin:reply:{ticket_id}")],
        [InlineKeyboardButton(text="⬅️ К заявкам", callback_data=f"admin:list:{status}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)

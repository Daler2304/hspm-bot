from aiogram.fsm.state import StatesGroup, State

class MailingToAll(StatesGroup):
    waiting_for_text = State()
    confirm_sending = State()
    in_progress = State()

class SendToUser(StatesGroup):
    waiting_for_id = State()
    waiting_for_text = State()
    confirm_sending = State()
from aiogram.fsm.state import State, StatesGroup


class SendMessageToAdminState(StatesGroup):
    waiting = State()

class WithdrawalState(StatesGroup):
    waiting = State()

class TimetableState(StatesGroup):
    waiting = State()

class StudyState(StatesGroup):
    choose_form = State()
    choose_institute = State()
    choose_group = State()

class UpdateNotifyTime(StatesGroup):
    waiting = State()

class WaitingForForwardMessage(StatesGroup):
    waiting = State()

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from aiogram.filters import Command

from keyboard.send_msg_to_user_by_id import cancel_entering_user_id
from states.admin_states import SendToUser
from config import ADMIN_ID

router = Router()

@router.message(Command("send_to_user"), lambda c: int(c.from_user.id) == int(ADMIN_ID))
async def start_parsing_timetable(message: Message, state: FSMContext):
    await message.answer("Пришлите ID пользователя", reply_markup=cancel_entering_user_id())
    await state.set_state(SendToUser().waiting_for_id)
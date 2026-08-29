from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from keyboard.feedback import cancel_chat_to_admin
from states.user_states import SendMessageToAdminState

router = Router()


@router.callback_query(F.data.in_(["chat_to_admin"]))
async def callback(call: CallbackQuery, state: FSMContext):
    if call.data == "chat_to_admin":
        await state.set_state(SendMessageToAdminState.waiting)
        await call.message.edit_text(
            f"Следующее сообщение будет отправлено администратору.\nВы также можете сообщить об ошибках в работе бота☺️",
            reply_markup=cancel_chat_to_admin(),
        )

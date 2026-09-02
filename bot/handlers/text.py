import datetime

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from config import ADMIN_ID
from db.queries import (
    get_user_group,
    get_user_notification_time,
    get_user_study_form,
    set_card_number,
    set_date_offset,
    set_user_notification_time,
)
from handlers.timetable import get_timetable
from keyboard.profile import submit_card_number
from keyboard.time_kb import time_kb
from keyboard.timetable import cancel_entering_date, timetable_keyboard
from states.user_states import (
    SendMessageToAdminState,
    TimetableState,
    UpdateNotifyTime,
    WithdrawalState,
)

router = Router()
# ожидание ввода текста для отправки админу
@router.message(SendMessageToAdminState.waiting)
async def forward_to_admin(message: Message, state: FSMContext):
    if message.from_user.username:
        sent_message = await message.bot.send_message(
            ADMIN_ID,
            f"📨 Сообщение от @{message.from_user.username}:\n\n{message.text}"
        )
    else:
        sent_message = await message.bot.send_message(
            ADMIN_ID,
            f"📨 Сообщение от {message.from_user.id}:\n\n{message.text}"
        )

    # 🔒 Закрепляем сообщение
    await message.bot.pin_chat_message(
        chat_id=ADMIN_ID,
        message_id=sent_message.message_id,
        disable_notification=True  # чтобы без уведомления
    )

    await message.answer("✅ Ваше сообщение отправлено!")
    await state.clear()

# ожидание ввода даты
@router.message(TimetableState.waiting)
async def go_to_date(message: Message, state: FSMContext):
    try:
        dt = datetime.datetime.strptime(message.text, "%d.%m.%Y").date()

        today = datetime.date.today()
        offset = (dt - today).days
        await set_date_offset(user_id=message.chat.id, offset=offset)

        user_group = await get_user_group(message.chat.id)
        form = await get_user_study_form(message.chat.id)
        text, urls = await get_timetable(user_group, offset, form)

        await message.bot.delete_message(message.chat.id, message.message_id-1)
        await message.answer(
            text=text,
            reply_markup=timetable_keyboard(urls),
        )
        await state.clear()
    except Exception as e:
        await message.answer(text="Неверный формат ввода", reply_markup=cancel_entering_date())
        print(e)


@router.message(WithdrawalState.waiting)
async def waiting_for_card_number(message: Message):
    await set_card_number(message.chat.id, message.text)
    await message.answer(f"Номер карты: {message.text}", reply_markup=submit_card_number())


@router.message(UpdateNotifyTime.waiting)
async def waiting_for_notify_time(message: Message, state: FSMContext, **data):
    try:
        input_data = message.text.strip()

        parsed_time = datetime.datetime.strptime(input_data, "%H:%M").time()

        # Если всё успешно, сохраняем в базу
        await set_user_notification_time(message.from_user.id, parsed_time)

        time = await get_user_notification_time(message.from_user.id)
        await message.answer(f"✅Время установлено на <b>{parsed_time:%H:%M}</b>", reply_markup=time_kb(time))
        await state.clear()
    except ValueError:
        await message.answer("⚠️Пожалуйста, введите время в формате ЧЧ:ММ (например, 09:00 или 21:30)")

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from aiogram.exceptions import TelegramBadRequest

from db.queries import get_user_group, get_date_offset, set_date_offset, get_user_study_form
from states.user_states import TimetableState

from handlers.timetable import get_timetable

from keyboard.timetable import timetable_keyboard, cancel_entering_date

router = Router()

@router.callback_query(F.data.in_(["timetable", "prev", "now", "next", "go_to_date", "cancel_entering_date"]))
async def timetable_callback_handler(call: CallbackQuery, state: FSMContext):
    user_id = call.from_user.id
    user_group = await get_user_group(user_id)
    offset = int(await get_date_offset(user_id))
    form = await get_user_study_form(call.from_user.id)
    if call.data == "timetable":
        text, urls = await get_timetable(user_group, offset, form)
        await call.message.edit_text(text=text, reply_markup=timetable_keyboard(urls))

    elif call.data == "prev":
        offset -= 1
        text, urls = await get_timetable(user_group, offset, form)
        await set_date_offset(user_id=user_id, offset=offset)
        try:
            await call.message.edit_text(text=text, reply_markup=timetable_keyboard(urls))  # Добавлены urls
        except TelegramBadRequest:
            pass
        except Exception as e:
            print(e)
            await call.message.answer(text=text, reply_markup=timetable_keyboard(urls))

    elif call.data == "now":
        offset = 0
        text, urls = await get_timetable(user_group, offset, form)
        await set_date_offset(user_id=user_id, offset=offset)

        try:
            await call.message.edit_text(text=text, reply_markup=timetable_keyboard(urls))  # Добавлены urls
        except TelegramBadRequest:
            pass
        except Exception as e:
            print(e)
            await call.message.answer(text=text, reply_markup=timetable_keyboard(urls))

    elif call.data == "next":
        offset += 1
        text, urls = await get_timetable(user_group, offset, form)
        await set_date_offset(user_id=user_id, offset=offset)
        try:
            await call.message.edit_text(text=text, reply_markup=timetable_keyboard(urls))  # Добавлены urls
        except TelegramBadRequest:
            pass
        except Exception as e:
            print(e)
            await call.message.answer(text=text, reply_markup=timetable_keyboard(urls))


    elif call.data == "go_to_date":
        await state.set_state(TimetableState.waiting)
        try:
            await call.message.edit_text(text="Введите дату в формате дд.мм.гггг", reply_markup=cancel_entering_date())
        except TelegramBadRequest:
            pass

    elif call.data == "cancel_entering_date":
        text, urls = await get_timetable(user_group, offset, form)
        await state.clear()
        try:
            await call.message.edit_text(text=text, reply_markup=timetable_keyboard(urls))
        except TelegramBadRequest:
            pass
from aiogram import Router
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

from config import ADMIN_ID
from db.queries import register_user, get_user

from keyboard.study_form import study_form

router = Router()

@router.message(Command("start"))
async def start(message: Message):

    if len(message.text.split(" ")) == 2 and str(message.from_user.id) != str(message.text.split(" ")[-1]):
        ref_id = message.text.split(" ")[-1]
    else:
        ref_id = ADMIN_ID
    data = {
        "user_id": message.from_user.id,
        "first_name": message.from_user.first_name,
        "last_name": message.from_user.last_name,
        "username": message.from_user.username,
        "ref_id": ref_id,
    }
    req = await get_user(user_id=message.from_user.id)
    await register_user(data)

    if req is None:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=f"👤 {message.from_user.first_name}",
                        url=f"tg://user?id={message.from_user.id}"
                    )
                ]
            ]
        )

        await message.bot.send_message(
            chat_id=ref_id,
            text="По вашей ссылке присоединился новый пользователь:",
            reply_markup=kb
        )
    await message.answer(f"👋Привет! Это бот расписания «ВШПМ».", reply_markup=study_form())


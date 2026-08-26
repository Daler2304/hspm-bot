from aiogram import F, Router
from aiogram.types import ChatMemberUpdated

from db.queries import update_blocked_user

from config import ADMIN_ID

router = Router()

@router.my_chat_member(F.new_chat_member.status.in_(["kicked", "left"]))
async def blocked_by_user(event: ChatMemberUpdated):
    await update_blocked_user(event.from_user.id)
    await event.bot.send_message(ADMIN_ID,
    f"""Пользователь {event.from_user.id} удалил/заблокировал бота
Username: @{event.from_user.username}
Nickname: {event.from_user.first_name}
Статус: {event.new_chat_member.status}""")
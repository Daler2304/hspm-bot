import logging
import traceback

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    KeyboardButton,
    KeyboardButtonRequestChat,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from db.group_admin import (
    add_group,
    get_group,
    get_group_id,
    get_group_notify,
    get_group_notify_time,
    get_linked_group,
    get_thread_id,
    set_group_notify,
    set_group_notify_time,
    set_thread_id,
    unlink_group,
)

# DB
from keyboard.group_admin import enable_group_time_kb, group_settings, group_time_kb
from keyboard.main import main_menu
from states.user_states import WaitingForForwardMessage

router = Router()

keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(
                text="Отправить группу",
                request_chat=KeyboardButtonRequestChat(
                    request_id=1,
                    chat_is_channel=False,
                    user_administrator_rights=None,
                    bot_administrator_rights=None,
                ),
            )
        ],
        [KeyboardButton(text="Отменить", style="danger")],
    ],
    resize_keyboard=True,
)


@router.callback_query(F.data == "for_admins")
async def for_admins(call: CallbackQuery, state: FSMContext):
    group = await get_linked_group(owner_id=call.message.chat.id)
    if not group:
        await state.set_state(WaitingForForwardMessage.waiting)
        await call.message.answer(
            "Добавьте бота в <b>группу</b>\nПосле нажмите на кнопку ниже",
            reply_markup=keyboard,
        )
    else:
        text = ""
        thread_id = await get_thread_id(owner_id=call.from_user.id)

        if thread_id:
            text = "🗑Удалить тему"
            text_to_msg = "Тема: <b>📚 Расписание</b>"
        else:
            text = "📝Создать новую тему"
            text_to_msg = ""
        chat = await call.bot.get_chat(group)
        await call.message.edit_text(
            f"⚙️<b>Настройки группы</b>\n\nПривязанная группа: <b>{chat.title}</b>\n{text_to_msg}",
            reply_markup=group_settings(topic_text=text),
        )


@router.message(F.chat_shared, WaitingForForwardMessage.waiting)
async def group_selected(message: Message, state: FSMContext):
    chat = message.chat_shared
    if hasattr(chat, "chat_id"):
        group = await get_group_id(chat.chat_id)
        if group:
            await message.answer(text="Группа уже привязана к другому админу")
            return

        try:
            await message.bot.get_chat_member(
                chat_id=chat.chat_id, user_id=message.bot.id
            )

            await add_group(group_id=chat.chat_id, owner_id=message.from_user.id)
            getChat = await message.bot.get_chat(chat.chat_id)

            await state.clear()

            await message.answer(
                f"Успешно подключено: <b>{getChat.title}</b>",
                reply_markup=ReplyKeyboardRemove(),
            )
        except:
            await message.answer("Сначала добавьте бота в этот чат")


@router.message(F.text == "Отменить", WaitingForForwardMessage.waiting)
async def cancel_sending_group_handler(message: Message, state: FSMContext):
    msg = await message.answer("Отмена...", reply_markup=ReplyKeyboardRemove())
    await message.bot.delete_message(chat_id=message.chat.id, message_id=msg.message_id)
    await state.clear()
    await message.answer("📃<b>Главное меню</b>", reply_markup=main_menu())


@router.callback_query(F.data == "group_notify_settings")
async def group_notify_settings_handler(call: CallbackQuery):
    notify = await get_group_notify(owner_id=call.from_user.id)

    if notify:
        notification_time = await get_group_notify_time(call.from_user.id)

        await call.message.edit_text(
            f"Текущее время уведомлений\n<b>{notification_time:%H:%M}</b>",
            reply_markup=group_time_kb(notification_time),
        )
    else:
        await call.message.edit_text(
            "<b>Уведомления выключены</b>",
            reply_markup=enable_group_time_kb("🔔 Включить уведомления"),
        )


@router.callback_query(F.data == "turn_group_notify")
async def turn_group_notify_handler(call: CallbackQuery):
    user_id = call.from_user.id

    allow_notify = await get_group_notify(user_id)
    new_status = not allow_notify
    await set_group_notify(user_id, new_status)

    if not new_status:
        await call.message.edit_text(
            "<b>Уведомления выключены</b>",
            reply_markup=enable_group_time_kb("🔔 Включить уведомления"),
        )
    else:
        notification_time = await get_group_notify_time(user_id)

        await call.message.edit_text(
            f"Текущее время уведомлений\n<b>{notification_time:%H:%M}</b>",
            reply_markup=group_time_kb(notification_time),
        )

    await call.answer()


@router.callback_query(
    F.data.in_(
        ["group_hour_up", "group_hour_down", "group_minute_up", "group_minute_down"]
    )
)
async def change_time(call: CallbackQuery):
    t = await get_group_notify_time(call.from_user.id)

    changes = {
        "group_hour_up": t.replace(hour=(t.hour + 1) % 24),
        "group_hour_down": t.replace(hour=(t.hour - 1) % 24),
        "group_minute_up": t.replace(minute=(t.minute + 1) % 60),
        "group_minute_down": t.replace(minute=(t.minute - 1) % 60),
    }

    new_time = changes[call.data]

    await set_group_notify_time(call.from_user.id, new_time)

    try:
        await call.message.edit_text(
            text=f"Текущее время уведомлений\n<b>{new_time:%H:%M}</b>",
            reply_markup=group_time_kb(new_time),
        )

    except TelegramBadRequest:
        logging.error(traceback.format_exc())


@router.callback_query(F.data == "unlink_group")
async def unlink_group_handler(call: CallbackQuery):
    await unlink_group(call.from_user.id)
    await call.message.edit_text(
        text="✅<b>Группа успешно отвязана</b>", reply_markup=main_menu()
    )


@router.callback_query(F.data == "create_new_topic")
async def create_new_topic_handler(call: CallbackQuery):
    group_id = await get_group(owner_id=call.from_user.id)
    thread_id = await get_thread_id(call.from_user.id)
    if thread_id:
        await call.answer(text="Можно создать только одну тему", show_alert=True)
        return
    try:
        name = "📚 Расписание"
        topic = await call.bot.create_forum_topic(chat_id=group_id, name=name)
        if topic:
            await set_thread_id(
                owner_id=call.from_user.id, thread_id=topic.message_thread_id
            )
        await call.message.edit_text(
            text=f"✅Новая тема создана: <b>{name}</b>",
            reply_markup=group_settings("🗑Удалить тему"),
        )
    except:
        await call.answer(
            text="Не удалось создать тему.\nНазначьте бота администратором группы с правом «Управление темами».",
            show_alert=True,
        )


@router.callback_query(F.data == "delete_topic")
async def delete_topic_handler(call: CallbackQuery):
    group_id = await get_group(owner_id=call.from_user.id)
    thread_id = await get_thread_id(owner_id=call.from_user.id)

    try:
        await call.bot.delete_forum_topic(chat_id=group_id, message_thread_id=thread_id)
        await call.message.edit_text(
            text="✅Успешно удалена тема: 📚 Расписание",
            reply_markup=group_settings(topic_text="📝Создать новую тему"),
        )
    except Exception as e:
        ...
    finally:
        await set_thread_id(owner_id=call.from_user.id, thread_id=None)

from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def group_settings(topic_text=""):
    if topic_text=="📝Создать новую тему":
        builder = InlineKeyboardBuilder().add(
            InlineKeyboardButton(text="🔔Уведомления", callback_data="group_notify_settings"),
            InlineKeyboardButton(text="⛓️‍💥Отвязать группу", callback_data="unlink_group"),
            InlineKeyboardButton(text=topic_text, callback_data="create_new_topic"),
            InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_menu")
        )
        builder.adjust(2)
        return builder.as_markup()
    elif topic_text=="🗑Удалить тему":
        builder = InlineKeyboardBuilder().add(
            InlineKeyboardButton(text="🔔Уведомления", callback_data="group_notify_settings"),
            InlineKeyboardButton(text="⛓️‍💥Отвязать группу", callback_data="unlink_group"),
            InlineKeyboardButton(text=topic_text, callback_data="delete_topic"),
            InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_menu")
        )
        builder.adjust(2)
        return builder.as_markup()

def enable_group_time_kb(text):
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=text, callback_data="turn_group_notify"))
    builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="for_admins"))
    builder.adjust(1,1)
    return builder.as_markup()

def group_time_kb(time):
    hour = time.strftime("%H")
    minute = time.strftime("%M")

    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🔼", callback_data="group_hour_up"))
    builder.add(InlineKeyboardButton(text="🔼", callback_data="group_minute_up"))

    builder.add(InlineKeyboardButton(text=f"{hour}", callback_data=f"{hour}"))
    builder.add(InlineKeyboardButton(text=f"{minute}", callback_data=f"{minute}"))

    builder.add(InlineKeyboardButton(text="🔽", callback_data="group_hour_down"))
    builder.add(InlineKeyboardButton(text="🔽", callback_data="group_minute_down"))

    builder.add(InlineKeyboardButton(text="🔕 Выключить уведомления", callback_data="turn_group_notify"))
    builder.add(InlineKeyboardButton(text="⬅️ Назад", callback_data="for_admins"))

    builder.adjust(2,2,2,1)
    return builder.as_markup()

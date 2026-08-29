import datetime
import logging
import random
import traceback

from aiogram import F, Router, html
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, MessageEntity
from config import ADMIN_ID
from db.finance import get_user_withdrawals, new_withdrawal
from db.queries import (
    get_all_refs,
    get_balance,
    get_card_number,
    get_notify,
    get_user_by_id,
    get_user_group,
    get_user_notification_time,
    get_user_reg_date,
    set_balance,
    set_notify,
    set_user_notification_time,
)
from keyboard.main import back_to_menu, main_menu
from keyboard.profile import back_to_profile, cancel_entering_cardnum, profile_keyboard
from keyboard.time_kb import enable_time_kb, time_kb
from states.user_states import (
    SendMessageToAdminState,
    UpdateNotifyTime,
    WithdrawalState,
)
from utils.withdrawal_status import format_status
from version import __timetable_version__

router = Router()


@router.callback_query(F.data == "profile")
async def profile_callback(call: CallbackQuery):
    try:
        user_reg_date = await get_user_reg_date(call.message.chat.id)
        user_group = await get_user_group(call.message.chat.id)
        refs = await get_all_refs(call.message.chat.id)
        balance = await get_balance(call.message.chat.id)

        dt = datetime.datetime.strptime(str(user_reg_date), "%Y-%m-%d %H:%M:%S.%f")
        ref_link = f"https://t.me/hspm_robot?start={call.message.chat.id}"

        text = f"""👨‍🎓 ВШПМ Расписание 📚\n\n✅ Актуальное расписание\n✅ Быстрый доступ\n\nПрисоединяйся!"""
        uid = (
            str(call.message.chat.id)[0 : len(str(call.message.chat.id)) - 1]
            + "\u200b"
            + str(call.message.chat.id)[-1]
        )

        link = f"https://t.me/share/url?text={text}&url={ref_link}"

        await call.message.edit_text(
            text=f"""
👤 Профиль | {html.bold("ВШПМ")}

🆔 User ID: {html.bold(uid)}
🎓 Группа: {html.bold(user_group)}
📅 Дата регистрации: {html.bold(dt.strftime("%d.%m.%Y"))}

📍 Расписание обновлено: {html.bold(__timetable_version__)}

👥 Всего приглашено: {html.bold(refs)}

💎 Баланс: {html.bold(balance)} ₽
💸 Приглашай <i>друзей</i> и получай <b>деньги</b>!\n🎁 За каждого приглашенного друга - 2 руб. на счет!
Просто поделись ссылкой и получай вознаграждение за каждого нового пользователя!
""",
            disable_web_page_preview=True,
            reply_markup=profile_keyboard(link),
            entities=[
                MessageEntity(
                    type="text", length=len(str(call.message.chat.id)), offset=0
                )
            ],
        )
    except Exception as e:
        print(e)
        await call.answer("Возникла ошибка. Попробуйте заново /start", show_alert=True)


@router.callback_query(F.data == "withdrawal")
async def withdrawal_callback(call: CallbackQuery, state: FSMContext):
    balance = await get_balance(call.message.chat.id)
    if balance >= 50:
        try:
            await state.set_state(WithdrawalState().waiting)
            await call.message.edit_text(
                "Напишите номер карты (Mir)", reply_markup=cancel_entering_cardnum()
            )
        except Exception as e:
            logging.error(e)
            await call.message.answer(
                "Напишите номер карты (Mir)", reply_markup=cancel_entering_cardnum()
            )
    else:
        await call.answer("Минимальная сумма вывода 50 руб.")
        await state.clear()


@router.callback_query(F.data == "withdrawal_list")
async def withdrawal_list(call: CallbackQuery):
    user_id = call.message.chat.id

    withdrawals = await get_user_withdrawals(user_id)

    if not withdrawals:
        await call.message.edit_text(
            "💸 <b>Мои выводы</b>\n\nУ вас пока нет заявок на вывод.",
            reply_markup=back_to_profile(),
        )
        return

    lines = ["💸 <b>Мои выводы</b>\n"]

    for app_number, amount, status, date in withdrawals:
        icon, status_text = format_status(status)

        lines.append(
            f"{icon} <b>Заявка #{app_number}</b>\n"
            f"💰 Сумма: <b>{amount} ₽</b>\n"
            f"📅 Дата: {date:%d.%m.%Y %H:%M}\n"
            f"📌 Статус: <b>{status_text}</b>\n"
            f"──────────────"
        )

    await call.message.edit_text(
        "\n".join(lines), reply_markup=back_to_profile(), disable_web_page_preview=True
    )


@router.callback_query(F.data == "submit_card_number", WithdrawalState.waiting)
async def submit_card_number(call: CallbackQuery, state: FSMContext):
    await state.clear()
    balance = await get_balance(call.message.chat.id)
    card_number = await get_card_number(call.message.chat.id)
    time = datetime.datetime.now().strftime("%d.%m.%Y")
    application_number = random.randint(100000, 900000)
    data = {
        "user_id": call.message.chat.id,
        "application_number": application_number,
        "card_number": card_number,
        "amount": balance,
        "status": "in_progress",
    }
    if card_number:
        await set_balance(user_id=call.message.chat.id, amount=0)
        await new_withdrawal(data)
        await call.message.edit_text(f"""
<b>Ваша заявка на вывод средств успешно принята в обработку</b>.

<i>Детали операции</i>:
💸 Сумма: <b>{balance}</b> ₽
🪙 Счет зачисления: <b>{card_number}</b>
📅 Дата заявки: <b>{time}</b>
🔢 Номер заявки: <b>{application_number}</b>

⌛ Срок обработки: до <b>3</b> дней.

🔔 Вы получите уведомление, <b>когда средства будут переведены.</b>""")
        await call.message.bot.send_message(
            chat_id=ADMIN_ID, text=f"🔔 Новая заявка на вывод #{application_number}"
        )
    else:
        await call.message.answer("Что-то пошло не так. Возможно вывод приостановлен")


@router.callback_query(F.data == "notification_settings")
async def notification_settings(call: CallbackQuery):
    notify = await get_notify(call.message.chat.id)
    if not notify:
        await call.message.edit_text(
            text="Уведомления выключены",
            reply_markup=enable_time_kb("🔔Включить уведомления"),
        )
    else:
        notification_time = await get_user_notification_time(call.from_user.id)

        await call.message.edit_text(
            text=f"""Текущее время уведомлений\n<b>{notification_time.strftime("%H:%M")}</b>""",
            reply_markup=time_kb(notification_time),
        )


@router.callback_query(
    F.data.in_(
        ["hour_up", "hour_down", "minute_up", "minute_down", "enter_notify_time"]
    )
)
async def change_time(call: CallbackQuery, state: FSMContext):
    if call.data == "enter_notify_time":
        await state.set_state(UpdateNotifyTime().waiting)
        await call.message.edit_text(text="Введите время в формате ЧЧ:ММ")

    else:
        t = await get_user_notification_time(call.from_user.id)

        changes = {
            "hour_up": t.replace(hour=(t.hour + 1) % 24),
            "hour_down": t.replace(hour=(t.hour - 1) % 24),
            "minute_up": t.replace(minute=(t.minute + 1) % 60),
            "minute_down": t.replace(minute=(t.minute - 1) % 60),
        }

        new_time = changes[call.data]

        await set_user_notification_time(call.from_user.id, new_time)

        try:
            await call.message.edit_text(
                text=f"Текущее время уведомлений\n<b>{new_time:%H:%M}</b>",
                reply_markup=time_kb(new_time),
            )

        except TelegramBadRequest:
            logging.error(traceback.format_exc())


@router.callback_query(F.data == "turn_notify")
async def turn_notify(call: CallbackQuery):

    user_id = call.from_user.id

    current_status = await get_notify(user_id)
    new_status = not current_status
    await set_notify(user_id, new_status)

    if new_status:
        # 🔔 ВКЛЮЧИЛИ уведомления
        user = await get_user_by_id(call.from_user.id)

        time = user[8]
        await call.message.edit_text(
            text=f"Текущее время уведомлений\n<b>{time.strftime('%H:%M')}</b>",
            reply_markup=time_kb(time),
        )

    else:
        await call.message.edit_text(
            text="Уведомления выключены",
            reply_markup=enable_time_kb("🔔Включить уведомления"),
        )


@router.callback_query(F.data == "news")
async def news(call: CallbackQuery):
    await call.message.edit_text(
        """<b>Добавили расписание преподавателей в отдельном <a href="https://t.me/hspm_tbot">боте</a></b>.""",
        reply_markup=back_to_menu(),
    )


@router.callback_query(
    F.data == "cancel_sending_to_admin", SendMessageToAdminState.waiting
)
async def cancel_sending_to_admin(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("📃Главное меню", reply_markup=main_menu())

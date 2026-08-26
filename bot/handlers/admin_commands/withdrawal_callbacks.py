from aiogram import Router, F
from aiogram.types import CallbackQuery
from db.finance import (
    update_withdrawal_status,
    get_withdrawal_by_application,
    return_money, get_all_withdrawals_short,
)
from config import ADMIN_ID
from aiogram.exceptions import TelegramBadRequest
import logging

from keyboard.admin_withdrawals_list import withdrawals_list_kb

router = Router()


async def notify_user(bot, user_id: int, app_number: int, status: str, admin_decision: str = ""):
    """Уведомление пользователя о решении по заявке"""
    status_messages = {
        "done": "✅ Ваша заявка на вывод №{app_number} была выполнена!",
        "returned": "↩ Средства по заявке на вывод №{app_number} возвращены на ваш баланс. Причина: {reason}",
        "rejected": "❌ Ваша заявка на вывод №{app_number} была отклонена. Причина: {reason}"
    }

    try:
        if status in status_messages:
            message = status_messages[status].format(
                app_number=app_number,
                reason=admin_decision if admin_decision else "не указана"
            )
            await bot.send_message(user_id, message)
            logging.info(f"User {user_id} notified about withdrawal {app_number} - status: {status}")
        else:
            logging.warning(f"Unknown status for notification: {status}")
    except Exception as e:
        logging.error(f"Failed to notify user {user_id}: {e}")


@router.callback_query(F.data.startswith("wd_"))
async def withdrawal_action(call: CallbackQuery):
    # Проверяем, является ли пользователь админом
    if int(call.from_user.id) != int(ADMIN_ID):
        return

    try:
        # Парсим данные: wd_action:app_number или wd_action:app_number:reason
        parts = call.data.split(":")
        action = parts[0]
        app_number = int(parts[1])
        admin_decision = parts[2] if len(parts) > 2 else ""

        # Получаем детали заявки
        withdrawal_data = await get_withdrawal_by_application(app_number)
        if not withdrawal_data:
            await call.answer("Заявка не найдена", show_alert=True)
            return

        user_id, amount = withdrawal_data

        if action == "wd_done":
            await update_withdrawal_status(app_number, "done")
            await notify_user(call.bot, user_id, app_number, "done", admin_decision)
            await call.message.edit_text(f"✅ Заявка №{app_number} выполнена\n")
            await call.answer()

        elif action == "wd_return":
            await return_money(user_id, amount)
            await update_withdrawal_status(app_number, "returned")
            await notify_user(call.bot, user_id, app_number, "returned", admin_decision)
            await call.message.edit_text(f"↩ Средства по заявке №{app_number} возвращены\n"
                                         f"Сумма: {amount}₽\n")
            await call.answer()

        elif action == "wd_reject":
            await update_withdrawal_status(app_number, "rejected")
            await notify_user(call.bot, user_id, app_number, "rejected", admin_decision)
            await call.message.edit_text(f"❌ Заявка №{app_number} отклонена\n")
            await call.answer()

        else:
            await call.answer("Неизвестное действие", show_alert=True)

    except ValueError as e:
        logging.error(f"ValueError in withdrawal_action: {e}")
        await call.answer("Некорректный формат данных", show_alert=True)
    except TelegramBadRequest as e:
        logging.error(f"TelegramBadRequest: {e}")
        await call.answer()
    except Exception as e:
        logging.error(f"Error processing callback: {e}")
        await call.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data=="back_to_withdrawal_list")
async def back_to_withdrawal(call: CallbackQuery):
    data = await get_all_withdrawals_short()

    if not data:
        await call.message.edit_text("Заявок на вывод нет")
        return
    try:
        await call.message.edit_text(
            "📋 <b>Заявки на вывод средств</b>",
            reply_markup=withdrawals_list_kb(data)
        )
    except Exception as e:
        logging.error(f"Error processing callback: {e}")
        await call.answer(
            "📋 <b>Заявки на вывод средств</b>",
            reply_markup=withdrawals_list_kb(data)
        )


# # Альтернативный вариант с inline-кнопками для быстрых ответов
# @router.callback_query(F.data.startswith("quick_reason_"))
# async def quick_reason_selection(call: CallbackQuery):
#     """Быстрый выбор стандартных причин"""
#     if int(call.from_user.id) != int(ADMIN_ID):
#         await call.answer("Нет прав", show_alert=True)
#         return
#
#     try:
#         # Формат: quick_reason_action:app_number:reason_type
#         _, action_with_prefix, app_number, reason_type = call.data.split(":")
#         action = action_with_prefix.replace("quick_", "wd_")
#
#         reasons = {
#             "fraud": "Подозрение в мошенничестве",
#             "wrong_data": "Неверные реквизиты",
#             "not_available": "Способ вывода временно недоступен",
#             "min_amount": "Сумма ниже минимальной",
#             "technical": "Технические проблемы",
#             "other": "Другая причина"
#         }
#
#         reason_text = reasons.get(reason_type, "Не указана")
#
#         # Собираем callback data с причиной
#         callback_data = f"{action}:{app_number}:{reason_text}"
#
#         # Создаем inline-кнопку для подтверждения с причиной
#         from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
#
#         confirm_keyboard = InlineKeyboardMarkup(
#             inline_keyboard=[
#                 [
#                     InlineKeyboardButton(
#                         text="✅ Подтвердить с этой причиной",
#                         callback_data=callback_data
#                     )
#                 ],
#                 [
#                     InlineKeyboardButton(
#                         text="✏️ Ввести свою причину",
#                         callback_data=f"ask_reason_{action.replace('wd_', '')}:{app_number}"
#                     )
#                 ]
#             ]
#         )
#
#         await call.message.edit_text(
#             f"Причина: {reason_text}\n"
#             f"Подтвердите действие для заявки №{app_number}:",
#             reply_markup=confirm_keyboard
#         )
#         await call.answer()
#
#     except Exception as e:
#         logging.error(f"Error in quick_reason: {e}")
#         await call.answer("Ошибка", show_alert=True)
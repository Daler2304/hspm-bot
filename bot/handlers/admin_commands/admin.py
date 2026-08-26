import asyncio
from aiogram import Router, Bot, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest
from aiogram.filters import StateFilter

from keyboard.send_msg_to_user_by_id import cancel_entering_message_to_user
from states.admin_states import SendToUser


from states.admin_states import MailingToAll
from db.queries import get_all_users, get_user_by_id_to_send_msg
from config import ADMIN_ID

router = Router()


# === Начало рассылки ===
@router.message(Command("send_all"), StateFilter(None))
async def start_mailing(message: Message, state: FSMContext):
    """Начинает процесс рассылки"""
    if int(message.chat.id) != int(ADMIN_ID):
        return

    users = await get_all_users()
    total_users = len(users)

    if total_users == 0:
        await message.answer("📭 Нет пользователей для рассылки")
        return

    # Сохраняем данные в FSM
    await state.update_data(
        total_users=total_users,
        users=users
    )

    # Запрашиваем текст рассылки
    await message.answer(
        "📝 <b>Режим рассылки</b>\n\n"
        f"📊 Будет отправлено: <code>{total_users}</code> пользователям\n\n"
        "✏️ <b>Введите текст рассылки:</b>\n"
        "• Можно использовать HTML-разметку\n"
        "• Для отмены используйте /cancel",
        parse_mode="HTML"
    )

    # Устанавливаем состояние ожидания текста
    await state.set_state(MailingToAll.waiting_for_text)


# === Получение текста рассылки ===
@router.message(MailingToAll.waiting_for_text)
async def process_mailing_text(message: Message, state: FSMContext):
    """Обрабатывает введенный текст и показывает предпросмотр"""
    text = message.text or message.caption or ""

    # Проверка на команду отмены
    if text.startswith('/cancel'):
        await state.clear()
        await message.answer("❌ Рассылка отменена")
        return

    # Минимальная проверка текста
    if len(text.strip()) < 3:
        await message.answer("❌ Текст слишком короткий. Введите текст для рассылки:")
        return

    data = await state.get_data()
    total_users = data.get('total_users', 0)

    # Сохраняем текст
    await state.update_data(mailing_text=text)

    # Показываем предпросмотр и запрашиваем подтверждение
    preview = (
        f"📋 <b>Предпросмотр рассылки</b>\n\n"
        f"👥 <b>Кому:</b> {total_users} пользователей\n\n"
        f"📄 <b>Текст:</b>\n"
        f"{text[:300]}{'...' if len(text) > 300 else ''}\n\n"
        f"<i>Начать рассылку?</i>"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Начать", callback_data="mailing_confirm"),
            InlineKeyboardButton(text="✏️ Изменить", callback_data="mailing_edit")
        ],
        [InlineKeyboardButton(text="❌ Отменить", callback_data="mailing_cancel")]
    ])

    try:
        # Отправляем предпросмотр
        await message.answer(preview, reply_markup=keyboard, parse_mode="HTML")
        await state.set_state(MailingToAll.confirm_sending)
    except Exception as e:
        await message.answer(f"❌ Ошибка форматирования текста: {e}\nПопробуйте еще раз:")


# === Обработка кнопок подтверждения ===
@router.callback_query(MailingToAll.confirm_sending)
async def handle_mailing_confirm(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Обрабатывает подтверждение/отмену рассылки"""
    action = callback.data

    if action == "mailing_cancel":
        await state.clear()
        await callback.message.edit_text("❌ Рассылка отменена")
        await callback.answer()
        return

    if action == "mailing_edit":
        await state.set_state(MailingToAll.waiting_for_text)
        await callback.message.edit_text("✏️ Введите новый текст рассылки:")
        await callback.answer()
        return

    if action == "mailing_confirm":
        data = await state.get_data()
        users = data.get('users', [])
        text = data.get('mailing_text', '')

        if not users or not text:
            await callback.answer("❌ Ошибка: данные не найдены", show_alert=True)
            await state.clear()
            return

        # Начинаем рассылку
        await state.set_state(MailingToAll.in_progress)
        await callback.message.edit_text("🔄 <b>Начинаю рассылку...</b>", parse_mode="HTML")
        await callback.answer()

        # Запускаем асинхронную рассылку
        asyncio.create_task(execute_mailing(bot, users, text, callback.from_user.id, state))


# === Основная функция рассылки ===
async def execute_mailing(bot: Bot, users: list, text: str, admin_id: int, state: FSMContext):
    """Выполняет рассылку с защитой от ограничений"""
    total = len(users)
    successful = 0
    failed = 0
    failed_users = []

    # Сохраняем начальные данные
    await state.update_data(
        mailing_successful=0,
        mailing_failed=0,
        mailing_total=total,
        mailing_failed_users=[]
    )

    # Статусное сообщение
    try:
        status_msg = await bot.send_message(
            admin_id,
            f"🚀 <b>Рассылка начата</b>\n\n"
            f"📊 Всего пользователей: <code>{total}</code>\n"
            f"✅ Успешно: <code>0</code>\n"
            f"❌ Ошибок: <code>0</code>\n"
            f"📈 Прогресс: <code>0%</code>",
            parse_mode="HTML"
        )
    except:
        status_msg = None

    # Отправляем сообщения
    for i, user in enumerate(users):
        user_id = user[0]  # Предполагаем, что user[0] содержит ID пользователя

        try:
            # Отправка с повторными попытками
            success, error = await send_with_retry(bot, user_id, text)

            if success:
                successful += 1
            else:
                failed += 1
                failed_users.append((user_id, error))

            # Обновляем данные в состоянии
            await state.update_data(
                mailing_successful=successful,
                mailing_failed=failed,
                mailing_failed_users=failed_users
            )

            # Обновляем статус каждые 5 отправок или каждые 10%
            update_interval = max(5, total // 20)  # Не чаще чем 20 раз за всю рассылку
            if (i + 1) % update_interval == 0 or (i + 1) == total:
                if status_msg:
                    try:
                        progress = (i + 1) / total * 100
                        await status_msg.edit_text(
                            f"🔄 <b>Рассылка в процессе</b>\n\n"
                            f"📊 Всего пользователей: <code>{total}</code>\n"
                            f"✅ Успешно: <code>{successful}</code>\n"
                            f"❌ Ошибок: <code>{failed}</code>\n"
                            f"📈 Прогресс: <code>{i + 1}/{total}</code> (<code>{progress:.1f}%</code>)",
                            parse_mode="HTML"
                        )
                    except:
                        pass

            # Задержка для соблюдения лимитов (0.05-0.1 секунды на сообщение)
            await asyncio.sleep(0.08)

        except Exception as e:
            failed += 1
            failed_users.append((user_id, str(e)))

    # Формируем итоговый отчет
    success_rate = (successful / total * 100) if total > 0 else 0

    report = (
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"• 👥 Всего пользователей: <code>{total}</code>\n"
        f"• ✅ Успешно отправлено: <code>{successful}</code>\n"
        f"• ❌ Не отправлено: <code>{failed}</code>\n"
        f"• 📈 Успешность: <code>{success_rate:.1f}%</code>\n\n"
    )

    if failed_users:
        report += f"❌ <b>Ошибки:</b>\n"
        for user_id, error in failed_users:
            report += f"• <code>{user_id}</code>: {error[:100]}\n"

    # Кнопка для повторной отправки неудачным пользователям
    keyboard = None
    print(failed_users)
    if failed > 0:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text=f"🔄 Повторить для {failed} пользователей",
                callback_data=f"mailing_retry:{failed}"
            )]
        ])

    try:
        await bot.send_message(admin_id, report, reply_markup=keyboard, parse_mode="HTML")
    except:
        # Если не получается отправить с HTML, отправляем без него
        await bot.send_message(admin_id, report, reply_markup=keyboard)

    # Очищаем состояние
    await state.clear()

    # Удаляем статусное сообщение
    if status_msg:
        try:
            await status_msg.delete()
        except:
            pass


# === Функция отправки с повторными попытками ===
async def send_with_retry(bot: Bot, user_id: int, text: str, max_retries: int = 3) -> tuple[bool, str]:
    """Отправляет сообщение с повторными попытками"""
    for attempt in range(max_retries):
        try:
            await bot.send_message(user_id, text, parse_mode="HTML")
            return True, ""

        except TelegramRetryAfter as e:
            # Если API просит подождать
            wait_time = e.retry_after
            await asyncio.sleep(wait_time)

        except TelegramBadRequest as e:
            # Пользователь заблокировал бота или не существует
            if "chat not found" in str(e).lower() or "blocked" in str(e).lower():
                return False, "Пользователь заблокировал бота"
            elif "user is deactivated" in str(e).lower():
                return False, "Аккаунт удален"
            else:
                if attempt == max_retries - 1:
                    return False, f"Ошибка запроса: {str(e)[:50]}"

        except Exception as e:
            if attempt == max_retries - 1:
                return False, f"Неизвестная ошибка: {str(e)[:50]}"

    return False, "Не удалось отправить после всех попыток"


# === Повторная отправка неудачным пользователям ===
@router.callback_query(lambda c: c.data.startswith("mailing_retry:"))
async def retry_failed_mailing(callback: CallbackQuery, state: FSMContext):
    """Повторяет рассылку для неудачных пользователей"""
    await callback.answer()

    # Получаем список неудачных пользователей из предыдущей рассылки
    data = await state.get_data()
    failed_users = data.get('mailing_failed_users', [])

    if not failed_users:
        await callback.message.edit_text("❌ Нет пользователей для повторной отправки")
        return

    # Запрашиваем текст (можно использовать тот же или новый)
    await state.update_data(retry_users=[uid for uid, _ in failed_users])
    await callback.message.edit_text(
        "✏️ Введите текст для повторной отправки (или отправьте тот же текст):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📋 Использовать тот же текст", callback_data="use_same_text")]
        ])
    )
    await state.set_state(MailingToAll.waiting_for_text)


@router.callback_query(MailingToAll.waiting_for_text)
async def use_same_text_handler(callback: CallbackQuery, state: FSMContext):
    """Использует тот же текст для повторной отправки"""
    if callback.data == "use_same_text":
        data = await state.get_data()
        text = data.get('mailing_text', '')

        if text:
            retry_users = data.get('retry_users', [])
            await state.set_state(MailingToAll.confirm_sending)

            preview = (
                f"📋 <b>Повторная отправка</b>\n\n"
                f"👥 <b>Кому:</b> {len(retry_users)} пользователей\n\n"
                f"📄 <b>Текст:</b>\n"
                f"{text[:300]}{'...' if len(text) > 300 else ''}\n\n"
                f"<i>Начать рассылку?</i>"
            )

            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Начать", callback_data="retry_confirm")],
                [InlineKeyboardButton(text="❌ Отменить", callback_data="mailing_cancel")]
            ])

            await callback.message.edit_text(preview, reply_markup=keyboard, parse_mode="HTML")
            await callback.answer()


@router.message(SendToUser.waiting_for_id)
async def waiting_for_id_handler(message: Message, state: FSMContext):
    try:
        uid = message.text
        flag = False
        if uid.isalnum():
            res = await get_user_by_id_to_send_msg(uid)
            if res:
                flag = True
        if flag:
            await state.update_data(user_id=uid)
            await state.set_state(SendToUser.waiting_for_text)
            bot_msg = await message.answer(
                "Пришлите сообщение",
                reply_markup=cancel_entering_message_to_user()
            )

            await state.update_data(last_bot_message_id=bot_msg.message_id)
        else:
            await message.answer(text=f"Не найден пользователь с таким ID: {uid}")
    except:
        await message.answer("Неправильный формат ID пользователя")


@router.message(SendToUser.waiting_for_text)
async def waiting_for_text_handler(message: Message, state: FSMContext):
    data = await state.get_data()

    # удаляем прошлое сообщение бота
    last_bot_message_id = data.get("last_bot_message_id")
    try:
        await message.bot.delete_message(
            chat_id=message.chat.id,
            message_id=last_bot_message_id
        )
    except:
        pass

    # сохраняем текст
    await state.update_data(text=message.text)

    await state.set_state(SendToUser.confirm_sending)

    bot_msg = await message.answer(
        f"Ваш текст:\n{message.text}",
        reply_markup=cancel_entering_message_to_user(submit=True)
    )

    # сохраняем новое сообщение бота
    await state.update_data(last_bot_message_id=bot_msg.message_id)

@router.callback_query(F.data=="cancel_entering_message_to_user", SendToUser.confirm_sending)
async def cancel_entering_message_to_user_handler(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer("Отменена отправка")


@router.callback_query(F.data == "cancel_entering_user_id", SendToUser.waiting_for_id)
async def cancel_entering_message_to_user_handler(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer("Отменена отправка")


@router.callback_query(F.data == "submit_entering_message_to_user", SendToUser.confirm_sending)
async def submit_entering_message_to_user_handler(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = int(data.get('user_id'))
    text = data.get('text')
    await call.message.bot.send_message(chat_id=user_id, text=text)
    await call.message.answer(f"✅Сообщение отправлено UID: {user_id}")
    await state.clear()

@router.callback_query(F.data == "")
async def cancel_submitting_message_to_user(call: CallbackQuery, state: FSMContext):
    await state.clear()

from aiogram import F, Router
from aiogram.types import CallbackQuery

from keyboard.main import main_menu

router = Router()

@router.callback_query(F.data=="accept_agreement")
async def accept_agreement(call: CallbackQuery):
    await call.message.edit_text("📃<b>Главное меню</b>", reply_markup=main_menu())

@router.callback_query(F.data=="reject_agreement")
async def reject_agreement_callback(call: CallbackQuery):
    await call.message.edit_text(text="""❌ Вы отказались от пользовательского соглашения
    
Если вы передумаете — просто начните диалог заново и подтвердите согласие.""")
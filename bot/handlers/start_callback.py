from aiogram import F, Router, html
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from config import (
    FORMS,
    IMT_DAY,
    IMT_EVENING,
    IMT_MAGISTER,
    IPTO_DAY,
    IPTO_EVENING,
    IPTO_MAGISTER,
)
from db.queries import (
    clear_user_institute_and_group,
    set_user_group,
    set_user_institute,
    set_user_study_form,
)
from keyboard.groups import GroupsListKb
from keyboard.institutes import institutes_keyboard
from keyboard.main import main_menu
from keyboard.study_form import study_form
from states.user_states import StudyState

router = Router()
groups = IMT_EVENING + IPTO_EVENING + IMT_DAY + IPTO_DAY + IMT_MAGISTER + IPTO_MAGISTER


@router.callback_query(F.data.in_(groups))
async def callback_groups(call: CallbackQuery, state: FSMContext):
    user_id = call.from_user.id
    group = call.data
    await state.clear()
    res = await set_user_group(user_id, group)
    if res:
        await call.message.edit_text(
            f"Выбрана группа {html.bold(call.data)}✅", reply_markup=main_menu())
    else:
        await call.message.edit_text(
            "Возникла ошибка при работе с ботом\nПожалуйста начните сначала /start"
        )


@router.callback_query(F.data.in_(FORMS))
async def callback_forms(call: CallbackQuery, state: FSMContext):
    await state.update_data(study_form=call.data)

    await state.set_state(StudyState.choose_institute)
    await set_user_study_form(call.from_user.id, call.data)
    await call.message.edit_text(
        f"{html.bold(call.data)} ✅",
        reply_markup=institutes_keyboard()
    )

@router.callback_query(F.data.in_(["imt", "ipto"]), StudyState.choose_institute)
async def institute_callback(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    form = data["study_form"]

    if call.data == "imt":
        if form == "Очное":
            markup = GroupsListKb().imt_day_keyboard()
        elif form == "Очно-заочное":
            markup = GroupsListKb().imt_evening_keyboard()
        else:
            markup = GroupsListKb().imt_magister_keyboard()

        await set_user_institute(call.from_user.id, "Институт медиатехнологий")

    else:  # ipto
        if form == "Очное":
            markup = GroupsListKb().ipto_day_keyboard()
        elif form == "Очно-заочное":
            markup = GroupsListKb().ipto_evening_keyboard()
        else:
            markup = GroupsListKb().ipto_magister_keyboard()

        await set_user_institute(
            call.from_user.id,
            "Институт полиграфических технологий и оборудования"
        )

    await state.set_state(StudyState.choose_group)

    await call.message.edit_text(
        "Выберите группу:",
        reply_markup=markup
    )


@router.callback_query(F.data.in_(["edit_group", "back_to_institutes", "back_to_menu", "back_to_study_form"]))
async def callbacks(call: CallbackQuery, state: FSMContext):
    if call.data == "edit_group":
        res = await clear_user_institute_and_group(call.from_user.id)
        if res:
            await call.message.edit_text(f"{html.bold("📃Выберите форму обучения")}", reply_markup=study_form())
        else:
            await call.message.answer(text="Возникла ошибка. Начните заново /start")

    elif call.data == "back_to_menu":
        await call.message.edit_text(f"📃{html.bold("Главное меню")}", reply_markup=main_menu())

    elif call.data == "back_to_study_form":
        await call.message.edit_text(f"{html.bold("📃Выберите форму обучения")}", reply_markup=study_form())
        await state.set_state(StudyState.choose_form)

    elif call.data == "back_to_institutes":
        await call.message.edit_text(f"{html.bold("📃Выберите институт")}", reply_markup=institutes_keyboard())
        await state.set_state(StudyState.choose_institute)

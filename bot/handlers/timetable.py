import json
import datetime
import os

from aiogram import html

weekdays_in_russian = {
    'Monday': 'Понедельник',
    'Tuesday': 'Вторник',
    'Wednesday': 'Среда',
    'Thursday': 'Четверг',
    'Friday': 'Пятница',
    'Saturday': 'Суббота',
    'Sunday': 'Воскресенье'
}

FORM = {
    "Очное": 'full-time',
    "Очно-заочное": "part-time",
    'Магистратура': "full-time"
}


async def get_date(offset=0):
    today = datetime.date.today()
    today += datetime.timedelta(days=offset)
    weekday = weekdays_in_russian[today.strftime('%A')]
    parity = today.isocalendar().week
    return [today, weekday, parity]


async def get_timetable(group_name, offset, form):
    if group_name is None:
        return "Группа не найдена. Пожалуйста, выберите группу заново.", None

    today, weekday, parity = await get_date(offset)
    week_name = str(today.strftime('%A'))

    start_date = datetime.date(2026, 9, 1)
    end_date = datetime.date(2026, 12, 31)
    form = FORM[form]
    if start_date <= today <= end_date:
        file = os.path.join(os.path.dirname(__file__), f"../groups/{form}/" + group_name + ".json")
        try:
            with open(file, 'r', encoding='utf-8') as f:
                data = json.load(f)

                timetable = data[str(parity % 2)][weekdays_in_russian[week_name].lower()]
                text = f"📅{html.bold(today.strftime('%d.%m.%Y'))}, {html.bold(weekday)}\n\n"
                urls_set = set()
                urls = []
                flen = len(timetable)

                for i, e in enumerate(timetable, 1):
                    text += f"🎓<b>{e['subject']}</b>\n"
                    text += f"👤<b>{e['teacher']}</b>\n"
                    text += f"⌛️<b>{e['time']}</b>\n"
                    text += f"🏢<b>{e['auditory']}</b>\n"
                    if flen != i:
                        text += "\n✦✦✦✦✦✦✦✦✦✦✦✦✦✦✦✦\n\n"
                    if e["location"] not in urls_set and e["location"] != "":
                        urls.append(e["location"])
                        urls_set.add(e["location"])
                return text, urls
        except (FileNotFoundError, KeyError, json.JSONDecodeError) as e:
            return f"Расписание временно недоступно для вашей группы.\nПриносим свои извинения", None

    return f"""{html.bold(today.strftime(f'%d.%m.%Y'))}, {html.bold(weekdays_in_russian[today.strftime("%A")])}
❗️️Дата находится вне диапазона учебного семестра❗️""", None

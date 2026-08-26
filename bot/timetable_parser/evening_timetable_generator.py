import re
import json
from pathlib import Path
from openpyxl import load_workbook

def get_location(aud):
    if aud:
        if aud != "ДО" and aud != "ДОТ":
            if aud.startswith("Д"):
                return "https://yandex.ru/maps/-/CLfXzM6J"
            elif aud.startswith("В"):
                return "https://yandex.ru/maps/-/CLfXv-P5"
            elif aud.startswith("М"):
                return "https://yandex.ru/maps/-/CLfXvPPk"
            elif aud.startswith("С"):
                return "https://yandex.ru/maps/-/CLfXrS83"
        elif aud == "ДОТ":
            return "https://lms.sutd.ru/"

    return None

def evening_timetable_gen(path, group):

    filename = Path(__file__).parent / "xls_files" / "part-time" / path
    workbook = load_workbook(filename, data_only=True)
    sheet = workbook.worksheets[0]

    nrows = sheet.max_row
    ncols = sheet.max_column

    find = False
    col = 0
    for i_col in range(1, ncols):
        for j_row in range(1, nrows):
            if sheet.cell(row=j_row, column=i_col).value == group:
                col = i_col
                find = True
                break
        if find:
            break

    timetable = {
        "0": {
            "понедельник": [],
            "вторник": [],
            "среда": [],
            "четверг": [],
            "пятница": [],
            "суббота": [],
            "воскресенье": []
        },
        "1": {
            "понедельник": [],
            "вторник": [],
            "среда": [],
            "четверг": [],
            "пятница": [],
            "суббота": [],
            "воскресенье": []
        }
    }

    for i in range(6, nrows):
        template = {
            "subject": "",
            "teacher": "",
            "time": "",
            "auditory": "",
            "location": ""
        }
        data = sheet.cell(i, col).value or ""


        if i < 10:
            day_of_week = sheet.cell(6, 1).value
        elif i < 14:
            day_of_week = sheet.cell(10, 1).value
        elif i < 18:
            day_of_week = sheet.cell(14, 1).value
        elif i < 22:
            day_of_week = sheet.cell(18, 1).value
        elif i < 26:
            day_of_week = sheet.cell(22, 1).value
        else:
            day_of_week = sheet.cell(26, 1).value


        time = sheet.cell(i, 2).value if i % 2 == 0 else sheet.cell(i - 1, 2).value

        # проверка наличия времени рядом с предметом
        if re.match(r"(\d{2}:\d{2}-\d{2}:\d{2})", data):
            time = re.search(r"(\d{2}:\d{2}-\d{2}:\d{2})", data).group()
            pat = re.search(r"([A-Za-zА-Яа-я].*?\([а-я].{0,4}\..*?\)).*?([А-Яа-я].*?\..*?\.)", data)

        elif len(data.split(";")) == 2 and ")" in data.split(";")[0]:
            pat = re.findall(r"([0-9A-Za-zА-Яа-я].*?\([а-я].{0,4}\..*?\)).*?([А-Яа-я].*?\..*?\.).*?([А-Я].*?\d{3})",data)


        else:
            try:
                pat = re.search(
                    r"([0-9A-Za-zА-Яа-я].*?)(\([а-я].{0,4}\..*?\)).*?([А-Яа-я].*?\..*?\.), ([А-Я0-9]*).? (\(.*\)) ([А-Яа-я].*?\..*?\.), ([А-Я].*)",
                    data)

                if pat is None:
                    raise ValueError()

                if pat and len(pat.groups()) == 7:
                    subject, sub1_raw, sub1_teacher, sub1_auditory, sub2_raw, sub2_teacher, sub2_auditory = pat.groups()

                    # Добавляем для 1 подгруппы
                    timetable[f"{i % 2}"][day_of_week].append({
                        "subject": subject + sub1_raw,
                        "teacher": sub1_teacher,
                        "time": time,
                        "auditory": sub1_auditory,
                        "location": ""
                    })

                    # Добавляем для 2 подгруппы
                    timetable[f"{i % 2}"][day_of_week].append({
                        "subject": subject + sub2_raw,
                        "teacher": sub2_teacher,
                        "time": time,
                        "auditory": sub2_auditory,
                        "location": ""
                    })
                    continue
            except:
                pat = re.search(r"([0-9A-Za-zА-Яа-я].*?\([а-я].{0,4}\..*?\)).*?([А-Яа-я].*?\..*?\.)", data)

        if pat:
            if type(pat) == list:
                for pt in pat:
                    new_entry = {
                        "subject": pt[0],
                        "teacher": pt[1],
                        "auditory": pt[2],
                        "time": time,
                        "location": get_location(pt[2])
                    }

                    timetable[f"{i % 2}"][day_of_week].append(new_entry)
                continue
            else:
                template["subject"] = pat.group(1)
                template["teacher"] = pat.group(2)
                template["time"] = time
                auditory = re.search(r"[А-Я]?\d{3}", data)

                if auditory:
                    template["auditory"] = auditory.group()
                    template["location"] = get_location(auditory.group())
                else:
                    template["auditory"] = sheet.cell(i, col+1).value
                    template["location"] = get_location(sheet.cell(i, col+1).value)


        else:
            auditory = sheet.cell(i, col+1).value
            if data and auditory != "":
                template["auditory"] = auditory
                template["time"] = time
                template["subject"] = data
                template["location"] = get_location(auditory)

        if template["subject"] != "":
            timetable[f"{i % 2}"][day_of_week].append(template)

    empty_day_element = {
        "subject": "Нет занятий",
        "teacher": "---",
        "time": "---",
        "auditory": "---",
        "location": ""
    }


    for group_id, group_schedule in timetable.items():
        for day, lessons in group_schedule.items():
            if not lessons:
                timetable[group_id][day] = [empty_day_element]

    output_dir = Path(__file__).parent.parent / "groups" / "part-time"

    with open(output_dir / f"{group}.json", "w", encoding="utf-8") as file:
        json.dump(timetable, file, ensure_ascii=False, indent=2)
    return None

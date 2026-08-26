import os
import asyncio
from pathlib import Path

from xls2xlsx import XLS2XLSX
from openpyxl import load_workbook

from config import (
    IMT_EVENING,
    IMT_MAGISTER,
    IMT_DAY,
    IPTO_EVENING,
    IPTO_DAY,
    IPTO_MAGISTER
)

from timetable_parser.day_timetable_generator import day_timetable_gen
from timetable_parser.evening_timetable_generator import evening_timetable_gen


DAY = IMT_DAY + IPTO_DAY + IMT_MAGISTER + IPTO_MAGISTER
EVENING = IMT_EVENING + IPTO_EVENING


def find_groups_in_file(path: str, groups: list[str]) -> set[str]:
    """
    Синхронная функция поиска групп в Excel файле
    """
    wb = load_workbook(path, read_only=True, data_only=True)
    sheet = wb.worksheets[0]

    found = set()

    for row in sheet.iter_rows(values_only=True):
        for cell in row:
            if cell in groups:
                found.add(cell)

    wb.close()

    return found


def convert_xls_to_xlsx(base_path: Path):
    """
    Конвертация всех .xls файлов в .xlsx
    """
    list_d = os.listdir(base_path)

    for el in list_d:
        for file in os.listdir(base_path / el):

            if file.endswith(".xls"):

                filename = base_path / el / file
                new_file = filename.with_suffix(".xlsx")

                XLS2XLSX(str(filename)).to_xlsx(new_file)

                os.remove(filename)


async def start_parsing():
    """
    Главная функция парсинга расписания
    """

    base_path = Path(__file__).parent / "xls_files"

    # 1. Конвертация XLS → XLSX (в отдельном потоке)
    await asyncio.to_thread(convert_xls_to_xlsx, base_path)

    day_time_paths = os.listdir(base_path / "full-time")
    evening_time_paths = os.listdir(base_path / "part-time")

    # ---------------------------
    # FULL TIME
    # ---------------------------
    for path in day_time_paths:

        full_path = base_path / "full-time" / path
        print(f"\n🔍 Сканирую файл: {path}")

        groups_in_file = await asyncio.to_thread(
            find_groups_in_file,
            full_path,
            DAY
        )

        for gr in groups_in_file:

            print(f"  ✅ {path} → {gr}")

            await asyncio.to_thread(
                day_timetable_gen,
                path,
                gr
            )

    # ---------------------------
    # PART TIME
    # ---------------------------
    for path in evening_time_paths:

        full_path = base_path / "part-time" / path
        print(f"\n🔍 Сканирую файл: {path}")

        groups_in_file = await asyncio.to_thread(
            find_groups_in_file,
            full_path,
            EVENING
        )

        for gr in groups_in_file:

            print(f"  ✅ {path} → {gr}")

            await asyncio.to_thread(
                evening_timetable_gen,
                path,
                gr
            )
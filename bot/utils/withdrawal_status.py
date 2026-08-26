def format_status(status: str) -> tuple[str, str]:
    match status:
        case "done":
            return "🟢", "Выполнено"
        case "returned":
            return "🔵", "Возвращено"
        case "rejected":
            return "🔴", "Отказано"
        case "in_progress":
            return "⚪", "В обработке"
        case _:
            return "❓", status

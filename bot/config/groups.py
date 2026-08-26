from bot.config import (
    IMT_DAY, IMT_EVENING, IMT_MAGISTER,
    IPTO_DAY, IPTO_EVENING, IPTO_MAGISTER
)

GROUPS = {
    "imt": {
        "day": IMT_DAY,
        "evening": IMT_EVENING,
        "magister": IMT_MAGISTER,
    },
    "ipto": {
        "day": IPTO_DAY,
        "evening": IPTO_EVENING,
        "magister": IPTO_MAGISTER,
    }
}

def get_groups(institute: str, study_form: str) -> list[str]:
    return GROUPS[institute][study_form]

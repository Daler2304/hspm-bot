import datetime
from typing import Any

from db.pool import get_pool


async def execute_query(query: str, params: tuple = (), fetch: str | None = None):
    """
    Универсальная функция для выполнения запросов через пул.

    fetch:
        - 'one'   -> cur.fetchone()
        - 'all'   -> cur.fetchall()
        - None    -> ничего не возвращаем (INSERT/UPDATE/DELETE)
    """

    pool = await get_pool()

    async with pool.connection() as conn, conn.cursor() as cur:
        await cur.execute(query, params)
        if fetch == "one":
            return await cur.fetchone()
        elif fetch == "all":
            return await cur.fetchall()
        return None


async def get_allowed_notify_user():
    now = datetime.datetime.now().strftime("%H:%M")

    query = """
            SELECT *
            FROM users
            WHERE notification_time = %s
              AND agreement = TRUE
              AND allowed_notify = TRUE
              AND (group_name is not NULL or group_name = '')
              AND (
                    last_notify_date IS NULL
                    OR last_notify_date != CURRENT_DATE
              )"""
    rows = await execute_query(query, (now,), fetch="all")
    return rows if rows else None


async def get_all_users():
    req = await execute_query(query='SELECT user_id FROM users', fetch='all')
    return req if req else 0


async def register_user(data: dict) -> None:
    query = "select user_id from users where user_id = %s"
    req = await execute_query(query=query, params=(data['user_id'],), fetch='one')

    if not req:

        query = """
            INSERT INTO users (user_id, first_name, last_name, username, ref_id)
            VALUES (%s, %s, %s, %s, %s)
        """
        params = (
            data.get("user_id"),
            data.get("first_name"),
            data.get("last_name"),
            data.get("username"),
            data.get("ref_id")
        )
        await add_to_balance(data.get('ref_id'), 2)
        await execute_query(query=query, params=params)


async def get_user(user_id: int):
    req = await execute_query(
        query="select user_id from users where user_id = %s",
        params=(user_id,),
        fetch='one'
    )
    return req[0] if req else None

async def get_user_by_id(user_id: int):
    req = await execute_query(
        query="select * from users where user_id = %s",
        params=(user_id,),
        fetch='one'
    )
    return req if req else None

async def get_date_offset(user_id: int) -> int:
    req = await execute_query(query="select offset_date from users where user_id = %s", params=(user_id,), fetch='one')
    return req[0] if req else 0


async def set_date_offset(user_id: int, offset: int) -> None:
    await execute_query(query="update users set offset_date = %s where user_id = %s", params=(offset, user_id,))


async def get_user_group(user_id: int):
    req = await execute_query(
        query="select group_name from users where user_id = %s",
        params=(user_id,),
        fetch='one',
    )
    return req[0] if req else None


async def set_user_institute(user_id: int, institute_name: str):
    await execute_query(
        query="update users set institute_name = %s where user_id = %s",
        params=(institute_name, user_id,),
    )
    return True


async def set_user_group(user_id: int, group_name: str):
    req = await execute_query(
        query="select user_id from users where user_id = %s",
        params=(user_id,),
        fetch='one',
    )
    if req:
        await execute_query(
            query="update users set group_name = %s where user_id = %s",
            params=(group_name, user_id,),
        )
        return True
    return False


async def set_user_study_form(user_id: int, study_form: str):
    req = await execute_query(
        query="select user_id from users where user_id = %s",
        params=(user_id,),
        fetch='one',
    )
    if req:
        await execute_query(
            query="update users set study_form = %s where user_id = %s",
            params=(study_form, user_id,),
        )

async def get_user_study_form(user_id: int):
    req = await execute_query("select study_form from users where user_id = %s", params=(user_id,), fetch='one')
    return req[0] if req else None


async def clear_user_institute_and_group(user_id: int):
    if await execute_query("select user_id from users where user_id = %s", params=(user_id,), fetch='one'):
        await execute_query(
            query="update users set institute_name = NULL, group_name = NULL where user_id = %s",
            params=(user_id,),
        )
        return True
    else:
        return False


async def get_user_reg_date(user_id: int):
    req = await execute_query("select user_id from users where user_id = %s", params=(user_id,), fetch='one')
    if req:
        new_req = await execute_query(
            query="select reg_date from users where user_id = %s", params=(user_id,), fetch='one'
        )
        if new_req:
            return new_req[0]
    return None

async def get_all_refs(user_id: int):
    req = await execute_query(
        query="select user_id from users where ref_id = %s", params=(user_id,), fetch='all'
    )
    return len(req) if req else 0

async def get_balance(user_id: int):
    req = await execute_query(
        query="select balance from users where user_id = %s", params=(user_id,), fetch='one'
    )
    return req[0] if req else 0

async def add_to_balance(user_id: int, amount: int):
    req = await execute_query(
        query="select balance from users where user_id = %s", params=(user_id,), fetch='one'
    )
    if req:
        await execute_query(
            query="update users set balance = %s where user_id = %s",
            params=(amount+req[0], user_id,),
        )
    else:
        await set_balance(user_id, amount)


async def set_balance(user_id: int, amount: int = 0):
    await execute_query(
        query="update users set balance = %s where user_id = %s",
        params=(amount, user_id,)
    )

async def set_card_number(user_id: int, card_number: str):
    await execute_query(
        query="update users set card_number = %s where user_id = %s",
        params=(card_number, user_id,),
    )

async def get_card_number(user_id: int):
    req = await execute_query(
        """select card_number from users where user_id = %s""",
        params=(user_id,), fetch='one'
    )
    return req[0] if req else None

async def set_last_activity(user_id: int, last_activity):
    await execute_query("""update users set last_activity = %s where user_id = %s""", [last_activity, user_id,])


async def set_click_count(user_id: int):
    query = """SELECT click_count FROM users where user_id = %s"""
    res = await execute_query(
        query=query,
        params=(user_id,),
        fetch='one',
    )

    if res and isinstance(res[0], int):
        await execute_query(
            query="update users set click_count = %s where user_id = %s",
            params=(res[0]+1, user_id,),
        )


async def get_user_notification_time(user_id):
    req = await execute_query(
        query="""
            select notification_time from users
            where user_id = %s""",
        params=(user_id,),
        fetch='one',
    )

    return req[0] if req else None

async def set_user_notification_time(user_id, time):
    await execute_query(
        query="update users set notification_time = %s where user_id = %s",
        params=(time, user_id,),
    )


async def get_notify(user_id: int):
    query = """
    select allowed_notify from users where user_id = %s"""
    res = await execute_query(query=query, params=(user_id,), fetch='one')

    return res[0] if res else None


async def set_notify(user_id: int, allowed_notify: bool):
    await execute_query(
        query="update users set allowed_notify = %s where user_id = %s",
        params=(allowed_notify, user_id,))

async def update_last_notify_date(user_id: int, date: str):
    await execute_query(
        query="update users set last_notify_date = %s where user_id = %s",
        params=(date, user_id,),
    )


async def agreement(user_id: int):
    req = await execute_query(
        query="select agreement from users where user_id = %s", params=(user_id,),
        fetch='one',
    )

    return req[0] if req else False


async def set_agreement(user_id: int, value: bool):
    await execute_query(
        query="update users set agreement = %s where user_id = %s",
        params=(value, user_id,),
    )
    print(f"Agreement accepted by {user_id}")


async def update_blocked_user(user_id: int):
    await execute_query(
        query="""
            UPDATE users
            SET
                group_name = NULL,
                agreement = FALSE,
                balance = 0
            WHERE user_id = %s
        """,
        params=(user_id,),
    )


async def get_user_by_id_to_send_msg(user_id: int):
    req = await execute_query(
        query="""select user_id from users where user_id = %s""",
        params=(user_id,),
        fetch='one',
    )
    return req[0] if req else False


async def review(user_id: int):
    pass

async def get_user_profile(user_id: int) -> dict[str, Any] | None:
    query = """
        SELECT first_name, last_name, username
        FROM users
        WHERE user_id = %s
    """
    row = await execute_query(query, (user_id,), fetch="one")
    if row is None:
        return None

    first_name, last_name, username = row
    return {
        "first_name": first_name,
        "last_name": last_name,
        "username": username,
    }

async def update_user_profile(
    user_id: int,
    first_name: str | None,
    last_name: str | None,
    username: str | None,
) -> None:
    query = """
        UPDATE users
        SET first_name = %s,
            last_name = %s,
            username = %s
        WHERE user_id = %s
    """
    await execute_query(
        query,
        (first_name, last_name, username, user_id),
        fetch=None,
    )

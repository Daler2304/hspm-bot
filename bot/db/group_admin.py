import datetime

from db.queries import execute_query


async def get_group(owner_id: int):
    query = "SELECT * FROM groups WHERE owner_id = %s"
    req = await execute_query(query=query, params=(owner_id,), fetch="one")

    return req[0] if req else None


async def add_group(group_id, owner_id):
    query = "INSERT INTO groups (group_id, owner_id) VALUES (%s, %s)"
    await execute_query(query=query, params=(group_id, owner_id,))


async def get_linked_group(owner_id):
    query = "SELECT * FROM groups WHERE owner_id = %s"
    req = await execute_query(query=query, params=(owner_id,), fetch="one")

    return req[0] if req else None

async def get_group_id(group_id):
    query = "SELECT group_id FROM groups WHERE group_id = %s"
    req = await execute_query(query=query, params=(group_id,), fetch="one")

    return req[0] if req else None

async def get_group_notify_time(owner_id):
    req = await execute_query(
        query="""
            select notify_time from groups
            where owner_id = %s""",
        params=(owner_id,),
        fetch='one',
    )

    return req[0] if req else None


async def get_group_notify(owner_id):
    query = """
    select allowed_notify from users where user_id = %s"""
    res = await execute_query(query=query, params=(owner_id,), fetch='one')

    return res[0] if res else None


async def set_group_notify(owner_id):
    row = await execute_query(
        query="UPDATE groups SET allow_notify = NOT allow_notify WHERE owner_id = %s RETURNING allow_notify",
        params=(owner_id,),
        fetch="one")

    return row[0]


async def set_group_notify_time(owner_id, time):
    await execute_query(
        query="update groups set notify_time = %s where owner_id = %s",
        params=(time, owner_id,),
    )


async def unlink_group(owner_id):
    await execute_query(query="DELETE FROM groups WHERE owner_id = %s", params=(owner_id,))


async def get_allowed_notify_groups():
    now = datetime.datetime.now().strftime("%H:%M")
    req = await execute_query(
        """
        SELECT
            g.group_id,
            g.owner_id,
            g.notify_time,
            g.last_notify_date,
            g.allow_notify,
            u.group_name,
            u.study_form,
            g.thread_id
        FROM groups AS g
        JOIN users AS u
            ON u.user_id = g.owner_id
        WHERE g.allow_notify = TRUE
        AND (
              g.last_notify_date IS NULL
              OR g.last_notify_date != CURRENT_DATE
        )
          AND g.notify_time = %s
        """,
        params=(now,),
        fetch="all",
    )

    return req


async def update_group_last_notify_date(group_id: int, date):
    await execute_query(
        """
        UPDATE groups
        SET last_notify_date = %s
        WHERE group_id = %s
        """,
        (date, group_id),
    )


async def set_thread_id(owner_id, thread_id):
    query = "UPDATE groups SET thread_id = %s WHERE owner_id = %s"
    await execute_query(query=query, params=(thread_id, owner_id))

async def get_thread_id(owner_id):
    query = "SELECT thread_id FROM groups WHERE owner_id = %s"
    req = await execute_query(query=query, params=(owner_id,), fetch="one")
    return req[0]

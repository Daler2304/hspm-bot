from db.queries import execute_query


async def is_blocked(user_id: int):
    query = """
    SELECT blocked FROM users WHERE user_id = %s
    """
    res = await execute_query(query=query, params=(user_id,), fetch="one")
    return res[0] if res else False

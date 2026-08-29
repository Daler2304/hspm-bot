from db.queries import execute_query


async def new_withdrawal(data: dict):
    await execute_query(
        query="insert into finance (application_number, user_id, amount, card_number, status) values (%s, %s, %s, %s, %s)",
        params=(
            data.get("application_number"),
            data.get("user_id"),
            data.get("amount"),
            data.get("card_number"),
            data.get("status"),
        )
    )

async def get_user_withdrawals(user_id: int):
    query = """
    SELECT application_number, amount, status, withdrawal_date
    FROM finance
    WHERE user_id = %s
    ORDER BY withdrawal_date DESC
    """
    return await execute_query(
        query=query,
        params=(user_id,),
        fetch="all"
    )


async def get_all_withdrawals_short():
    query = """
    SELECT application_number, status
    FROM finance
    ORDER BY withdrawal_date DESC
    """
    return await execute_query(query=query, fetch="all")


async def get_withdrawal_full(app_number: int):
    query = """
    SELECT application_number, user_id, amount, card_number, status, withdrawal_date
    FROM finance
    WHERE application_number = %s
    """
    return await execute_query(
        query=query,
        params=(app_number,),
        fetch="one"
    )


async def update_withdrawal_status(application_number: int, status: str):
    query = """
    UPDATE finance
    SET status = %s
    WHERE application_number = %s
    """
    await execute_query(query=query, params=(status, application_number))



async def return_money(user_id: int, amount: int):
    query = """
    UPDATE users
    SET balance = balance + %s
    WHERE user_id = %s
    """
    await execute_query(query=query, params=(amount, user_id))


async def get_withdrawal_by_application(app_number: int):
    query = """
    SELECT user_id, amount
    FROM finance
    WHERE application_number = %s
    """
    return await execute_query(query=query, params=(app_number,), fetch="one")

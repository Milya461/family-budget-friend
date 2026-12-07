from app.db import execute, fetch_value


# This standalone copy starts empty. Users create their own categories and limits.
async def ensure_categories():
    return None


async def setup():
    # One-time cleanup of template categories from the initial standalone copy.
    # The marker prevents later user-created categories from being removed.
    cleaned = await fetch_value(
        "SELECT value FROM bot_settings WHERE key = 'friend_empty_setup_v1'"
    )
    if cleaned != "1":
        await execute("DELETE FROM monthly_category_budgets")
        await execute("DELETE FROM categories")
        await execute(
            """
            INSERT INTO bot_settings (key, value)
            VALUES ('friend_empty_setup_v1', '1')
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """
        )

    await execute(
        """
        INSERT OR IGNORE INTO savings (id, balance, monthly_target)
        VALUES (1, 0, 0)
        """
    )
    await execute(
        """
        INSERT OR IGNORE INTO bot_settings (key, value)
        VALUES ('monthly_life_budget', '0')
        """
    )
    await execute(
        """
        INSERT OR IGNORE INTO bot_settings (key, value)
        VALUES ('monthly_savings_target', '0')
        """
    )
    await execute(
        """
        INSERT OR IGNORE INTO bot_settings (key, value)
        VALUES ('currency', 'RUB')
        """
    )
    return {"success": True}

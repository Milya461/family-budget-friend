from app.db import execute


# Neutral starting categories. The acquaintance sets her own monthly limits.
CATEGORIES = (
    "Продукты",
    "Транспорт",
    "Дом и быт",
    "Здоровье",
    "Развлечения и кафе",
    "Одежда",
    "Красота",
    "Подписки",
    "Подарки и праздники",
    "Прочее",
)


async def ensure_categories():
    for name in CATEGORIES:
        await execute(
            """
            INSERT INTO categories (name, monthly_limit, is_active)
            VALUES (?, 0, 1)
            ON CONFLICT(name) DO NOTHING
            """,
            name,
        )


async def setup():
    await ensure_categories()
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

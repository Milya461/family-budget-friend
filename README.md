# Семейный бюджет — отдельная копия

Это самостоятельное приложение для другой семьи. Оно использует отдельный Cloudflare Worker и отдельную базу D1. Данные исходного приложения не копируются.

## Подготовка

1. Создать D1-базу `family-budget-friend-db`.
2. В Cloudflare D1 Console выполнить содержимое `schema.sql`.
3. После этого выполнить нейтрализацию начальных значений:

```sql
UPDATE savings SET monthly_target = 0 WHERE id = 1;

INSERT INTO bot_settings (key, value)
VALUES
    ('monthly_life_budget', '0'),
    ('monthly_savings_target', '0')
ON CONFLICT(key) DO UPDATE SET value = excluded.value;
```

4. Создать Worker `family-budget-friend` и подключить D1 binding с именем `DB` к базе `family-budget-friend-db`. ID базы уже указан в `wrangler.toml`.
5. Задать секрет Worker `WEB_APP_PASSWORD` — пароль для входа (не менее 12 символов).
6. Развернуть Worker из ветки `main`.

Не импортируйте операции, кредиты, зарплаты или настройки из исходной базы. Эта база должна оставаться отдельной и заполняться данными знакомой.

Cron в конфигурации используется только для служебного ежемесячного перерасчёта. Пользовательские уведомления не настраиваются.

import asyncio
import sys
import types
from unittest.mock import AsyncMock

# The Worker Response symbol is only needed at import time in these unit tests.
if "workers" not in sys.modules:
    workers_stub = types.ModuleType("workers")
    workers_stub.Response = type("Response", (), {})
    sys.modules["workers"] = workers_stub

from app import rebalancing, web_api





    monkeypatch.setattr(web_api, "ensure_rebalancing_tables", AsyncMock())
    execute = AsyncMock()
    monkeypatch.setattr(web_api, "execute", execute)
    monkeypatch.setattr(web_api, "fetch_value", AsyncMock(return_value=None))
    monkeypatch.setattr(
        web_api,
        "fetch_all",
        AsyncMock(side_effect=[categories, saved_rows]),
    )
    execute_many = AsyncMock()
    monkeypatch.setattr(web_api, "execute_many", execute_many)

    asyncio.run(web_api._apply_december_category_limits())

    statements = execute_many.await_args.args[0]
    saved = {
        params[1]: params[2]
        for sql, params in statements
        if "INSERT INTO monthly_category_budgets" in sql
    }
    assert len(saved) == len(values) - 1
    assert sum(saved.values()) == 95000
    assert any(
        "DELETE FROM monthly_category_budgets" in sql
        for sql, _ in statements
    )
    assert all(params[0] == "2026-12" for sql, params in statements
               if "INSERT INTO monthly_category_budgets" in sql)
    assert any(
        "manual_category_limits_2026_12_v2" in str(call.args)
        for call in execute.await_args_list
    )


def test_energy_drinks_are_hidden_only_from_december_limits(monkeypatch):
    categories = [
        {"id": 10, "name": "Энергетики", "monthly_limit": 0},
        {"id": 11, "name": "Алкоголь", "monthly_limit": 0},
    ]
    monkeypatch.setattr(rebalancing, "ensure_rebalancing_tables", AsyncMock())
    monkeypatch.setattr(
        rebalancing,
        "fetch_all",
        AsyncMock(side_effect=[categories, [], categories, []]),
    )

    december = asyncio.run(rebalancing.get_category_limits_for_month("2026-12"))
    november = asyncio.run(rebalancing.get_category_limits_for_month("2026-11"))

    assert [item["name"] for item in december] == ["Энергетики", "Алкоголь"]
    assert [item["name"] for item in november] == ["Энергетики", "Алкоголь"]


def test_save_month_category_limits_requires_every_active_category(monkeypatch):
    active = [
        {"id": 1, "name": "Продукты"},
        {"id": 2, "name": "Бензин"},
    ]
    saved = [
        {"category_id": 1, "monthly_limit": 20000},
        {"category_id": 2, "monthly_limit": 16000},
    ]
    monkeypatch.setattr(web_api, "ensure_rebalancing_tables", AsyncMock())
    monkeypatch.setattr(web_api, "fetch_all", AsyncMock(side_effect=[active, saved]))
    execute_many = AsyncMock()
    monkeypatch.setattr(web_api, "execute_many", execute_many)

    result = asyncio.run(web_api._save_month_category_limits(
        "2027-01",
        [
            {"category_id": 1, "monthly_limit": 20000},
            {"category_id": 2, "monthly_limit": 16000},
        ],
    ))

    assert result["success"] is True
    assert result["total"] == 36000
    execute_many.assert_awaited_once()
    statements = execute_many.await_args.args[0]
    assert all("VALUES (?, ?, ?, 'manual')" in sql for sql, _ in statements)
    assert all(params[0] == "2027-01" for _, params in statements)


def test_save_month_category_limits_rejects_missing_category(monkeypatch):
    monkeypatch.setattr(web_api, "ensure_rebalancing_tables", AsyncMock())
    monkeypatch.setattr(
        web_api,
        "fetch_all",
        AsyncMock(return_value=[
            {"id": 1, "name": "Продукты"},
            {"id": 2, "name": "Бензин"},
        ]),
    )
    execute_many = AsyncMock()
    monkeypatch.setattr(web_api, "execute_many", execute_many)

    try:
        asyncio.run(web_api._save_month_category_limits(
            "2027-01",
            [{"category_id": 1, "monthly_limit": 20000}],
        ))
    except ValueError as error:
        assert "каждой категории" in str(error)
    else:
        raise AssertionError("Expected missing category to be rejected")

    execute_many.assert_not_awaited()


def test_automatic_rebalance_preserves_manually_saved_limits(monkeypatch):
    saved = [{"id": 1, "name": "Продукты", "monthly_limit": 20000}]
    monkeypatch.setattr(rebalancing, "ensure_rebalancing_tables", AsyncMock())
    monkeypatch.setattr(rebalancing, "fetch_value", AsyncMock(return_value=1))
    monkeypatch.setattr(rebalancing, "fetch_all", AsyncMock(return_value=saved))
    execute = AsyncMock()
    monkeypatch.setattr(rebalancing, "execute", execute)

    result = asyncio.run(rebalancing.rebalance_next_month("2026-11"))

    assert result["success"] is True
    assert result["manual_limits_preserved"] is True
    assert result["target_month"] == "2026-12"
    assert result["categories"] == saved
    assert execute.await_count == 2

def test_create_category_saves_selected_month_limit_and_default(monkeypatch):
    monkeypatch.setattr(web_api, "get_moscow_today", lambda: __import__("datetime").date(2026, 12, 5))
    monkeypatch.setattr(web_api, "ensure_rebalancing_tables", AsyncMock())
    monkeypatch.setattr(web_api, "fetch_one", AsyncMock(return_value=None))
    execute = AsyncMock()
    monkeypatch.setattr(web_api, "execute", execute)
    monkeypatch.setattr(web_api, "fetch_value", AsyncMock(side_effect=[77, 2500]))

    result = asyncio.run(web_api._create_category("  Новый   расход ", "2026-12", 2500))

    assert result["success"] is True
    assert result["category"] == {"id": 77, "name": "Новый расход", "monthly_limit": 2500}
    assert result["month"] == "2026-12"
    assert execute.await_count == 2
    assert execute.await_args_list[0].args[1:] == ("Новый расход", 2500)
    assert execute.await_args_list[1].args[1:] == ("2026-12", 77, 2500)

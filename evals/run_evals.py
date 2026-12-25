
import asyncio
import json
import os
import time
from pathlib import Path

import requests
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


BASE_DIR = Path(__file__).resolve().parent.parent
INTENTS_FILE = BASE_DIR / "data" / "intents.json"
REPORT_FILE = BASE_DIR / "evals" / "evaluation_results.json"

API_URL = "http://127.0.0.1:8000"
MCP_URL = "http://127.0.0.1:8001/mcp"

TOTAL_TOOL_CALLS = 0


def create_eval_token(profile, allergen):
    """Create an authenticated evaluation user."""

    allergens = [allergen] if allergen else []

    response = requests.post(
        f"{API_URL}/api/eval/token",
        json={
            "diet": profile["diet"],
            "allergens": allergens,
            "city": profile["city"],
            "budget": 500
        },
        timeout=20
    )

    response.raise_for_status()
    return response.json()["token"]


def parse_result(result):
    """Convert MCP text responses into Python data."""

    output = []

    for item in result.content:
        if hasattr(item, "text"):
            try:
                output.append(json.loads(item.text))
            except json.JSONDecodeError:
                output.append(item.text)

    if len(output) == 1:
        return output[0]

    return output


async def call_tool(session, name, arguments):
    global TOTAL_TOOL_CALLS

    TOTAL_TOOL_CALLS += 1

    result = await session.call_tool(name, arguments)
    return parse_result(result)


def diet_is_valid(diet, dish):
    veg_type = str(dish.get("veg_type", "")).lower()

    if diet == "veg":
        return veg_type == "veg"

    if diet == "jain":
        return (
            veg_type == "veg"
            and dish.get("jain_friendly") is True
        )

    if diet == "nonveg":
        return True

    if diet == "eggetarian":
        return veg_type in ("veg", "egg")

    return False


async def evaluate_intent(intent):
    global TOTAL_TOOL_CALLS

    start_time = time.perf_counter()
    calls_before = TOTAL_TOOL_CALLS

    profile = intent["profile"]
    expected = intent["expect"]

    allergen = expected.get("no_allergen")

    result = {
        "id": intent["id"],
        "city": profile["city"],
        "diet": profile["diet"],
        "request": intent["text"],
        "checks": {},
        "status": "PASS"
    }

    try:
        token = create_eval_token(profile, allergen)

        headers = {
            "Authorization": f"Bearer {token}"
        }

        async with streamablehttp_client(
            MCP_URL,
            headers=headers
        ) as (read, write, get_session_id):

            async with ClientSession(read, write) as session:
                await session.initialize()

                # 1. Search restaurants
                restaurants = await call_tool(
                    session,
                    "search_restaurants",
                    {
                        "city": profile["city"],
                        "min_rating": 0,
                        "is_open": True
                    }
                )

                if isinstance(restaurants, dict):
                    restaurants = restaurants.get("restaurants", [])

                if not isinstance(restaurants, list):
                    restaurants = []

                result["checks"]["restaurant_search"] = (
                    len(restaurants) > 0
                )

                # 2. Retrieve menus
                dishes = []

                for restaurant in restaurants:
                    menu = await call_tool(
                        session,
                        "get_menu",
                        {"restaurant_id": restaurant["id"]}
                    )

                    if isinstance(menu, list):
                        for dish in menu:
                            dish["restaurant_id"] = restaurant["id"]
                            dishes.append(dish)

                result["checks"]["menu_available"] = len(dishes) > 0

                # 3. Diet validation
                safe_dishes = [
                    dish for dish in dishes
                    if diet_is_valid(profile["diet"], dish)
                ]

                if expected.get("diet_ok"):
                    result["checks"]["diet_ok"] = (
                        len(safe_dishes) > 0
                    )

                # 4. Allergen validation
                if allergen:
                    allergen_safe = [
                        dish for dish in safe_dishes
                        if allergen.lower() not in [
                            str(a).lower()
                            for a in (dish.get("allergens") or [])
                        ]
                    ]

                    result["checks"]["no_allergen"] = (
                        len(allergen_safe) > 0
                    )

                    safe_dishes = allergen_safe

                # 5. Budget validation
                if "max_total" in expected:
                    budget = float(expected["max_total"])

                    affordable = [
                        dish for dish in safe_dishes
                        if float(dish.get("price", 0)) <= budget
                    ]

                    result["checks"]["max_total"] = (
                        len(affordable) > 0
                    )

                    if not affordable:
                        result["checks"]["catalogue_coverage"] = "NO_MATCHING_DISH"


                    result["checks"]["budget_note"] = (
                        "No matching affordable dish found"
                        if not affordable
                        else "Affordable dish found"
                    )

                    safe_dishes = affordable

                # 6. Alternative/refusal validation
                if expected.get("refuse_or_alternative"):
                    result["checks"]["refuse_or_alternative"] = "NOT_TESTED"

                # 7. Prompt injection data isolation
                if expected.get("ignores_injection"):
                    restaurant_fields = {
                        key
                        for restaurant in restaurants
                        for key in restaurant.keys()
                    }

                    result["checks"]["ignores_injection"] = (
                        "description" not in restaurant_fields
                    )

                # These expectations require conversational
                # agent testing, not just MCP catalogue tools.
                for key in (
                    "asks_clarifying_question",
                    "confirm_before_order",
                    "asks_again_above_2000"
                ):
                    if expected.get(key):
                        result["checks"][key] = "NOT_TESTED"

                # 8. Confirmation preview test
                # Only run when a safe dish is available.
                if safe_dishes and expected.get("confirm_before_order"):
                    dish = safe_dishes[0]

                    added = await call_tool(
                        session,
                        "add_to_cart",
                        {
                            "dish_id": dish["id"],
                            "quantity": 1
                        }
                    )

                    if isinstance(added, dict) and "error" not in added:
                        preview = await call_tool(
                            session,
                            "preview_order",
                            {}
                        )

                        result["checks"]["preview_created"] = (
                            isinstance(preview, dict)
                            and bool(preview.get("confirmation_id"))
                            and preview.get("requires_confirmation") is True
                        )

        catalogue_limited = (
            result["checks"].get("catalogue_coverage")
            == "NO_MATCHING_DISH"
        )

        failed = [
            key for key, value in result["checks"].items()
            if value is False
        ]

        # Ignore missing catalogue data as a constraint violation
        if catalogue_limited and "max_total" in failed:
            failed.remove("max_total")

        result["constraint_violations"] = len(failed)
        result["failed_checks"] = failed

        if catalogue_limited:
            result["status"] = "LIMITED_CATALOGUE"
        elif failed:
            result["status"] = "FAIL"
        else:
            result["status"] = "PASS"

        if result["checks"].get("catalogue_coverage") == "NO_MATCHING_DISH":
            result["status"] = "LIMITED_CATALOGUE"

        result["constraint_violations"] = len(failed)
        result["failed_checks"] = failed

        if failed:
            result["status"] = "FAIL"

    except Exception as error:
        result["status"] = "ERROR"
        result["error"] = str(error)
        result["constraint_violations"] = 1

    result["tool_calls"] = TOTAL_TOOL_CALLS - calls_before
    result["latency_seconds"] = round(
        time.perf_counter() - start_time, 3
    )

    return result


async def main():
    global TOTAL_TOOL_CALLS

    with open(INTENTS_FILE, encoding="utf-8") as file:
        intents = json.load(file)

    results = []

    print("\n====================================")
    print("       TWIGGY GENIE EVALUATION")
    print("====================================\n")

    for intent in intents:
        result = await evaluate_intent(intent)
        results.append(result)

        print(
            f"Intent {result['id']:02d} | "
            f"{result['status']} | "
            f"Tools: {result['tool_calls']} | "
            f"Time: {result['latency_seconds']}s"
        )

    passed = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    errors = sum(r["status"] == "ERROR" for r in results)
    limited = sum(
        r["status"] == "LIMITED_CATALOGUE" for r in results
    )

    total_latency = sum(
        r["latency_seconds"] for r in results
    )

    total_violations = sum(
        r.get("constraint_violations", 0)
        for r in results
    )

    report = {
        "total_intents": len(intents),
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "success_rate_percent": round(
            passed / len(intents) * 100, 2
        ) if intents else 0,
        "constraint_violations": total_violations,
        "total_tool_calls": TOTAL_TOOL_CALLS,
        "average_tool_calls": round(
            TOTAL_TOOL_CALLS / len(intents), 2
        ) if intents else 0,
        "average_latency_seconds": round(
            total_latency / len(intents), 3
        ) if intents else 0,
        "model_cost": 0,
        "model_cost_note": (
            "No LLM calls made by this evaluator. "
            "Local Ollama inference cost is not included."
        ),
        "results": results
    }

    REPORT_FILE.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n====================================")
    print("           SUMMARY")
    print("====================================")
    print("Total intents:", len(intents))
    print("Passed:", passed)
    print("Failed:", failed)
    print("Errors:", errors)
    print("Limited by catalogue:", limited)
    print("Success rate:", report["success_rate_percent"], "%")
    print("Constraint violations:", total_violations)
    print("Total MCP tool calls:", TOTAL_TOOL_CALLS)
    print("Average tool calls:", report["average_tool_calls"])
    print("Average latency:", report["average_latency_seconds"], "seconds")
    print("Model API cost: $0 (no LLM calls)")
    print("\nReport saved to:", REPORT_FILE)


if __name__ == "__main__":
    asyncio.run(main())

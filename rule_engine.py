
import unicodedata


def get_fact(facts, fact_name):
    """Get a fact. Return None if it is missing."""
    return facts.get(fact_name)


def compare(fact_value, operator, expected_value):
    """Compare a fact using the required operator."""

    if operator == "is_missing":
        return fact_value is None

    # Missing values must be false for every other operator.
    if fact_value is None:
        return False

    if operator == "eq":
        return type(fact_value) == type(expected_value) and fact_value == expected_value

    if operator == "neq":
        return type(fact_value) == type(expected_value) and fact_value != expected_value

    if operator == "gt":
        return type(fact_value) in (int, float) and type(expected_value) in (int, float) and fact_value > expected_value

    if operator == "gte":
        return type(fact_value) in (int, float) and type(expected_value) in (int, float) and fact_value >= expected_value

    if operator == "lt":
        return type(fact_value) in (int, float) and type(expected_value) in (int, float) and fact_value < expected_value

    if operator == "lte":
        return type(fact_value) in (int, float) and type(expected_value) in (int, float) and fact_value <= expected_value

    if operator == "in":
        return isinstance(expected_value, list) and any(
            type(fact_value) == type(item) and fact_value == item
            for item in expected_value
        )

    if operator == "not_in":
        return isinstance(expected_value, list) and not any(
            type(fact_value) == type(item) and fact_value == item
            for item in expected_value
        )

    if operator == "contains_any":
        if not isinstance(fact_value, str) or not isinstance(expected_value, list):
            return False

        normalized_fact = unicodedata.normalize("NFC", fact_value).lower()

        return any(
            isinstance(item, str)
            and unicodedata.normalize("NFC", item).lower() in normalized_fact
            for item in expected_value
        )

    return False


def evaluate_condition(condition, facts):
    """Evaluate all, any, not, or a comparison condition."""

    if "all" in condition:
        return all(
            evaluate_condition(item, facts)
            for item in condition["all"]
        )

    if "any" in condition:
        return any(
            evaluate_condition(item, facts)
            for item in condition["any"]
        )

    if "not" in condition:
        return not evaluate_condition(condition["not"], facts)

    fact_name = condition["fact"]
    operator = condition["op"]
    expected_value = condition.get("value")

    fact_value = get_fact(facts, fact_name)

    return compare(fact_value, operator, expected_value)



def evaluate_rules(compiled_rules, facts):
    """Evaluate rules in priority order and collect matching rules."""

    enabled_rules = [
        rule for rule in compiled_rules
        if rule.get("enabled", True)
    ]

    # Lower priority number comes first.
    enabled_rules.sort(
        key=lambda rule: (rule.get("priority", 0), rule["id"])
    )

    matched_rules = []

    for rule in enabled_rules:
        if evaluate_condition(rule["when"], facts):
            matched_rules.append({
                "id": rule["id"],
                "decision": rule["then"]["decision"],
                "reason": rule["then"].get("reason", "NONE"),
                "freeze": rule["then"].get("freeze", False),
                "stop": rule.get("stop", False)
            })

            if rule.get("stop", False):
                break

    return matched_rules




import re
import json


def compile_rule(rule):
    text = rule["text"].lower()

    # Identify the amount condition
    match = re.search(r"amount is (\d+) taka or more", text)

    if not match:
        raise ValueError("Unsupported rule condition")

    amount = int(match.group(1))

    # Identify decision
    if "decline" in text:
        decision = "DECLINE"
    elif "hold" in text:
        decision = "HOLD"
    elif "approve" in text:
        decision = "APPROVE"
    else:
        raise ValueError("Unknown decision")

    # Identify reason
    if "account takeover" in text:
        reason = "ACCOUNT_TAKEOVER"
    else:
        reason = "NONE"

    return {
        "id": rule["id"],
        "when": {
            "fact": "event.amount",
            "op": "gte",
            "value": amount
        },
        "then": {
            "decision": decision,
            "reason": reason,
            "freeze": "freeze the account" in text
        },
        "stop": "don't check any further rules" in text
    }


def compile_rules(ruleset):
    compiled = []

    for rule in ruleset["rules"]:
        if not rule.get("enabled", True):
            continue

        compiled.append(compile_rule(rule))

    return compiled


from rule_engine import evaluate_condition, evaluate_rules

# Test 1: Comparison operators
facts = {
    "event.amount": 60000,
    "counterparty.is_new": True
}

assert evaluate_condition(
    {"fact": "event.amount", "op": "gte", "value": 50000}, facts
) is True

assert evaluate_condition(
    {"fact": "event.amount", "op": "lt", "value": 50000}, facts
) is False

# Test 2: Missing fact
assert evaluate_condition(
    {"fact": "event.missing", "op": "neq", "value": 100}, facts
) is False

# Test 3: all
assert evaluate_condition(
    {"all": [
        {"fact": "event.amount", "op": "gte", "value": 50000},
        {"fact": "counterparty.is_new", "op": "eq", "value": True}
    ]}, facts
) is True

# Test 4: any
assert evaluate_condition(
    {"any": [
        {"fact": "event.amount", "op": "lt", "value": 100},
        {"fact": "counterparty.is_new", "op": "eq", "value": True}
    ]}, facts
) is True

# Test 5: not
assert evaluate_condition(
    {"not": {"fact": "event.amount", "op": "lt", "value": 50000}}, facts
) is True

print("All basic evaluator tests passed!")


# Test 6: Rule ordering, disabled rules, and stop behavior

rules = [
    {
        "id": "R-03",
        "priority": 3,
        "enabled": True,
        "when": {"fact": "event.amount", "op": "gte", "value": 50000},
        "then": {"decision": "HOLD", "reason": "SUSPICIOUS_ACTIVITY"},
        "stop": False
    },
    {
        "id": "R-01",
        "priority": 1,
        "enabled": True,
        "when": {"fact": "event.amount", "op": "gte", "value": 50000},
        "then": {"decision": "DECLINE", "reason": "ACCOUNT_TAKEOVER", "freeze": True},
        "stop": True
    },
    {
        "id": "R-02",
        "priority": 1,
        "enabled": True,
        "when": {"fact": "event.amount", "op": "gte", "value": 50000},
        "then": {"decision": "HOLD", "reason": "SUSPICIOUS_ACTIVITY"},
        "stop": False
    },
    {
        "id": "R-00",
        "priority": 0,
        "enabled": False,
        "when": {"fact": "event.amount", "op": "gte", "value": 50000},
        "then": {"decision": "DECLINE", "reason": "ACCOUNT_TAKEOVER"},
        "stop": False
    }
]

result = evaluate_rules(rules, facts)

assert [rule["id"] for rule in result] == ["R-01"]
assert result[0]["decision"] == "DECLINE"
assert result[0]["reason"] == "ACCOUNT_TAKEOVER"
assert result[0]["freeze"] is True

print("All rule ordering tests passed!")



from rule_engine import compile_rule

sample_rule = {
    "id": "R-ATO-02",
    "priority": 1,
    "enabled": True,
    "text": "If the amount is 50000 Taka or more, decline it as an account takeover, freeze the account, and don't check any further rules."
}

compiled = compile_rule(sample_rule)

assert compiled["when"]["op"] == "gte"
assert compiled["when"]["value"] == 50000
assert compiled["then"]["decision"] == "DECLINE"
assert compiled["then"]["reason"] == "ACCOUNT_TAKEOVER"
assert compiled["then"]["freeze"] is True
assert compiled["stop"] is True

print("English compiler test passed!")


from rule_engine import compile_rules

ruleset = {
    "version": 1,
    "default": "APPROVE",
    "rules": [
        {
            "id": "R-ATO-02",
            "priority": 1,
            "enabled": True,
            "text": "If the amount is 50000 Taka or more, decline it as an account takeover, freeze the account, and don't check any further rules."
        }
    ]
}

result = compile_rules(ruleset)

assert len(result) == 1
assert result[0]["id"] == "R-ATO-02"

print("compile_rules test passed!")
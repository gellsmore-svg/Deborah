from deborah.runtime.interpreter import interpret_plan


def test_preflight_refuses_later_step_before_dispatch():
    calls = []
    plan = {
        "assumes": ["notes.read", "notes.publish"],
        "steps": [
            {"id": "read", "construct": "CALL", "action": "notes.read"},
            {"id": "publish", "construct": "CALL", "action": "notes.publish", "depends_on": ["read"]},
        ],
    }

    def handler(step, context):
        calls.append(step["id"])
        return {"status": "completed"}

    options = dict(handler=handler, validate_profile=None, allow_list={"notes.read"})
    result = interpret_plan(plan, preflight_capability_scope=True, **options)
    assert result.terminal == "refused"
    assert result.events[0]["id"] == "publish"
    assert calls == []
    interpret_plan(plan, enforce_capability_scope=True, **options)
    assert calls == ["read"]

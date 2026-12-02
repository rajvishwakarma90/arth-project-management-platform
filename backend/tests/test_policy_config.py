"""
UNIT TESTS for the CONFIGURABLE policies (policies.json + policy_loader.py).

What we prove here:
  1. The built-in policies.json is valid and covers every action.
  2. A broken policy file is REJECTED with a clear error (fail fast),
     instead of silently allowing or denying people.
  3. Changing the JSON really changes who is allowed - no Python edits.

Run them with:   python -m pytest tests/test_policy_config.py
"""

import json

import pytest

from app.authorization.actions import Action
from app.authorization.policy_engine import evaluate_rules
from app.authorization.policy_loader import PolicyConfigError, load_policies
from app.models import Project, ProjectMember, Task, TaskStatus, User


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def default_rules() -> dict:
    """The built-in policies.json as a plain Python dict (to copy and change)."""
    from app.authorization.policy_loader import DEFAULT_POLICY_FILE

    return json.loads(DEFAULT_POLICY_FILE.read_text(encoding="utf-8"))


def write_policy_file(tmp_path, data) -> str:
    """Save `data` as a JSON file in pytest's temporary folder, return its path."""
    path = tmp_path / "policies.json"
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return str(path)


@pytest.fixture
def owner():
    return User(id=1, name="Owner", email="owner@test.com")


@pytest.fixture
def member():
    return User(id=2, name="Member", email="member@test.com")


@pytest.fixture
def task():
    project = Project(id=10, name="Website", owner_id=1)
    project.members = [ProjectMember(user_id=1), ProjectMember(user_id=2)]
    task = Task(id=100, title="Fix bug", description="Details", status=TaskStatus.IN_PROGRESS,
                created_by=2, assignee_id=2, project_id=10)
    task.project = project
    return task


# ---------------------------------------------------------------------------
# 1. The real file
# ---------------------------------------------------------------------------
def test_default_policy_file_is_valid_and_covers_every_action():
    policies = load_policies()
    assert set(policies) == set(Action)


# ---------------------------------------------------------------------------
# 2. Broken files are rejected
# ---------------------------------------------------------------------------
def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(PolicyConfigError, match="not found"):
        load_policies(tmp_path / "nope.json")


def test_invalid_json_is_rejected(tmp_path):
    with pytest.raises(PolicyConfigError, match="not valid JSON"):
        load_policies(write_policy_file(tmp_path, "{ this is not json"))


def test_unknown_condition_is_rejected(tmp_path):
    rules = default_rules()
    rules["project:delete"][0]["any_of"] = ["is_projet_owner"]  # typo on purpose
    with pytest.raises(PolicyConfigError, match="unknown condition 'is_projet_owner'"):
        load_policies(write_policy_file(tmp_path, rules))


def test_unknown_action_is_rejected(tmp_path):
    rules = default_rules()
    rules["project:archive"] = [{"any_of": ["is_project_owner"], "deny": "No"}]
    with pytest.raises(PolicyConfigError, match="Unknown action 'project:archive'"):
        load_policies(write_policy_file(tmp_path, rules))


def test_missing_action_is_rejected(tmp_path):
    rules = default_rules()
    del rules["task:delete"]
    with pytest.raises(PolicyConfigError, match="No rules defined for: task:delete"):
        load_policies(write_policy_file(tmp_path, rules))


def test_rule_without_deny_message_is_rejected(tmp_path):
    rules = default_rules()
    del rules["task:view"][0]["deny"]
    with pytest.raises(PolicyConfigError, match="'deny' message is required"):
        load_policies(write_policy_file(tmp_path, rules))


def test_task_condition_on_project_action_is_rejected(tmp_path):
    # project:update gets a Project, which has no "created_by" -> must be refused.
    rules = default_rules()
    rules["project:update"][0]["any_of"] = ["is_task_creator"]
    with pytest.raises(PolicyConfigError, match="needs a task"):
        load_policies(write_policy_file(tmp_path, rules))


def test_unknown_required_field_is_rejected(tmp_path):
    rules = default_rules()
    rules["task:complete"][2]["required_fields"] = ["title", "colour"]
    with pytest.raises(PolicyConfigError, match="unknown task field 'colour'"):
        load_policies(write_policy_file(tmp_path, rules))


def test_bad_error_type_is_rejected(tmp_path):
    rules = default_rules()
    rules["task:view"][0]["error"] = "teapot"
    with pytest.raises(PolicyConfigError, match="'error' must be"):
        load_policies(write_policy_file(tmp_path, rules))


# ---------------------------------------------------------------------------
# 3. Editing the JSON changes behaviour (no code change)
# ---------------------------------------------------------------------------
def test_default_rules_owner_cannot_delete_in_progress_task(owner, task):
    rules = load_policies()[Action.TASK_DELETE]
    decision = evaluate_rules(rules, owner, task)
    assert decision.allowed is False
    assert decision.reason == "Only tasks with status 'Todo' can be deleted"


def test_removing_the_todo_rule_from_json_allows_the_delete(tmp_path, owner, task):
    rules = default_rules()
    rules["task:delete"] = [rules["task:delete"][0]]  # keep only "is_project_owner"
    custom = load_policies(write_policy_file(tmp_path, rules))

    assert evaluate_rules(custom[Action.TASK_DELETE], owner, task).allowed is True


def test_required_fields_come_from_json(tmp_path, member, task):
    # Add "due_date" as required for completion -> task without one is refused (422).
    rules = default_rules()
    rules["task:complete"][2]["required_fields"] = ["title", "description", "due_date"]
    custom = load_policies(write_policy_file(tmp_path, rules))

    decision = evaluate_rules(custom[Action.TASK_COMPLETE], member, task)
    assert decision.allowed is False
    assert decision.is_business_rule is True
    assert decision.reason == "Task cannot be completed. Missing required information: due_date"

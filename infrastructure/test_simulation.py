"""No network or credentials needed. Exercise all cloud branches using local fakes."""
from io import BytesIO
from unittest.mock import Mock
import pytest
from infrastructure.simulation import scenario

BASE = dict(depot="WH-B", days=3, usage=10, capacity=45)


@pytest.fixture
def client(monkeypatch):
    stub = Mock()
    for key in scenario.SETTINGS.values():
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(scenario, "service", Mock(return_value=stub))
    return stub


def run(action, **changes):
    return scenario.handler({**BASE, "action": action, **changes}, None)


def test_default_and_reserves(client):
    result = run("check")
    assert [result[k] for k in ("required", "load", "early", "enabled")] == [60, 45, 10, []]
    assert run("check", depot="WH-C", days=10, capacity=150)["load"] == 60
    for op in scenario.SETTINGS:
        with pytest.raises(ValueError):
            run(op)
    scenario.service.assert_not_called()


def test_routes(client, monkeypatch):
    monkeypatch.setenv("SIM_LOCATION", "1")
    line = [[77.35, 30.12], [78.03, 30.32]]
    client.calculate_routes.return_value = {"Routes": [{
        "Legs": [{"Geometry": {"LineString": line}}], "Summary": {"Distance": 80000, "Duration": 4800}}]}
    assert run("routes")["roads"][0]["points"] == line
    assert client.calculate_routes.call_args.kwargs["Origin"] == line[0]


def test_voice_and_brief(client, monkeypatch):
    monkeypatch.setenv("SIM_POLLY", "1")
    monkeypatch.setenv("SIM_MODEL", "test")
    client.synthesize_speech.return_value = {"AudioStream": BytesIO(b"foo")}
    client.converse.return_value = {"output": {"message": {"content": [{"reasoningContent": {}}, {"text": "draft"}]}}}
    assert run("voice") == {"audio": "Zm9v"}
    assert run("brief") == {"text": "draft"}


def test_model_selection(client, monkeypatch):
    monkeypatch.setenv("SIM_MODEL", "openai.gpt-oss-120b-1:0")
    options = run("check")
    assert len(options["models"]) == 3
    client.converse.return_value = {"output": {"message": {"content": [{"text": "draft"}]}}}
    for model in options["models"]:
        run("brief", model=model)
        assert client.converse.call_args.kwargs["modelId"] == model
    with pytest.raises(ValueError):
        run("brief", model="other")
    assert client.converse.call_count == 3


def test_explicit_actions(client, monkeypatch):
    monkeypatch.setenv("SIM_TABLE", "demo-presets")
    monkeypatch.setenv("SIM_TOPIC", "test-topic")
    run("save")
    item = client.put_item.call_args.kwargs["Item"]
    assert set(item) == {"scenario_id", "created", "days", "usage", "capacity", "depot"}
    with pytest.raises(ValueError):
        run("alert")
    client.publish.assert_not_called()
    run("alert", confirm=True)
    assert client.publish.call_args.kwargs["TopicArn"] == "test-topic"

def test_recovery(client, monkeypatch):
    monkeypatch.setenv("SIM_MODEL", "openai.gpt-oss-120b-1:0")
    client.converse.return_value = {"output": {"message": {"content": [{"text": "compare"}]}}}
    assert run("recovery", question="Why priority?") == {"text": "compare"}
    prompt = client.converse.call_args.kwargs["messages"][0]["content"][0]["text"]
    assert "hour 12" in prompt and "Why priority?" in prompt
    with pytest.raises(ValueError):
        run("recovery", question="x" * 401)
    with pytest.raises(ValueError):
        run("recovery", model="unknown")
    client.converse.return_value = {"output": {"message": {"content": [{"text": "10 extra"}]}}}
    with pytest.raises(ValueError):
        run("recovery")

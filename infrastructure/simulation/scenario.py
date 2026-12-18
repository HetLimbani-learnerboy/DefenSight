"""Private simulation integrations. No inventory, incident or audit writes."""
import base64
import os
import uuid
from contextlib import closing
from datetime import datetime, timezone

import boto3
from botocore.config import Config

DEPOTS = {"WH-B": ([77.35, 30.12], 110), "WH-C": ([78.17, 29.95], 60)}
MODELS = {"openai.gpt-oss-120b-1:0": "GPT-OSS 120B", "us.amazon.nova-pro-v1:0": "Nova Pro (US profile)",
          "deepseek.v3.2": "DeepSeek V3.2"}
SETTINGS = {"routes": "SIM_LOCATION", "brief": "SIM_MODEL", "voice": "SIM_POLLY",
            "save": "SIM_TABLE", "alert": "SIM_TOPIC"}


def service(name):
    return boto3.session.Session(profile_name=os.getenv("AWS_PROFILE")).client(
        name, region_name=os.getenv("SIM_REGION", "us-west-2"),
        config=Config(connect_timeout=4, read_timeout=15, retries={"total_max_attempts": 1}))


def enabled():
    return [op for op, key in SETTINGS.items() if os.getenv(key, "").strip()
            and (op not in ("routes", "voice") or os.environ[key] == "1")]


def handler(event, context):
    op = event["action"]
    depot = event["depot"]
    origin, spare = DEPOTS[depot]
    days, usage, capacity = (event[k] for k in ("days", "usage", "capacity"))
    if not all(type(x) is int for x in (days, usage, capacity)) or not (
            1 <= days <= 10 and 0 <= usage <= 30 and 1 <= capacity <= 150):
        raise ValueError("Invalid scenario")
    required = 30 + days * usage
    load = min(required, spare, capacity)
    early = max(0, days * usage - 20)
    text = (f"Fictional winter exercise. North shelter needs {required} kits in total. "
            f"{depot} can send {load} in this vehicle. The reserve gap is {required-load}. "
            f"Of the total, {early} kits are needed before day {days} delivery.")
    if op == "check":
        options = {"models": MODELS, "defaultModel": os.environ["SIM_MODEL"]} if os.getenv("SIM_MODEL") in MODELS else {}
        return {"text": text, "enabled": enabled(), "required": required, "load": load, "early": early, **options}
    if ("brief" if op == "recovery" else op) not in enabled():
        raise ValueError("Integration disabled")
    if op == "routes":
        result = service("geo-routes").calculate_routes(
            Origin=origin, Destination=[78.03, 30.32], TravelMode="Car",
            LegGeometryFormat="Simple", MaxAlternatives=1)
        return {"roads": [{"points": r["Legs"][0]["Geometry"]["LineString"],
                           "distance": r["Summary"]["Distance"], "duration": r["Summary"]["Duration"]}
                          for r in result["Routes"]]}
    if op in ("brief", "recovery"):
        default = os.environ["SIM_MODEL"]
        model = event.get("model", default)
        if model != default and (default not in MODELS or model not in MODELS):
            raise ValueError("Unknown briefing model")
        prompt = ("Explain this fictional exercise in two short sentences. Preserve all numbers. "
                  "Do not invent weather, routes, actions or real events. " + text)
        if op == "recovery":
            question = event.get("question", "")
            if not isinstance(question, str) or len(question) > 400:
                raise ValueError("Invalid question")
            prompt = (
                "Advise on a fictional medical kit drill in under 80 words. Compare all options "
                "and recommend one, or answer the operator question using only these facts. "
                "No actions or approvals. North shelter has 20 kits at hour zero, consumes 20 per "
                "18 hours continuously. Exhaustion at hour 18. Reserve target 50 at hour 24. "
                "Storm closes WH-B (108 km, 110 spare), earliest arrival hour 30. WH-C "
                "(52 km, 90 stock, 30 protected) can send two trucks of 30 each arriving together "
                "at hour 12 with priority clearance or hour 16 with routine clearance. "
                "Times include winter delays. Prefer largest safety margin. "
                "Both WH-C options leave 53 whole kits at hour 24, 3 whole kits above target. "
                "Give only qualitative trade-offs without numbers or arithmetic. Refer to the "
                "dashboard for quantities. Operator question: " + question)
        result = service("bedrock-runtime").converse(
            modelId=model,
            messages=[{"role": "user", "content": [{"text":
                prompt}]}],
            inferenceConfig={"maxTokens": 1024})
        answer = " ".join(block["text"] for block in result["output"]["message"]["content"]
                          if "text" in block).strip()
        if not answer or result.get("stopReason") == "max_tokens":
            raise ValueError("Incomplete briefing")
        if op == "recovery" and any(char.isdigit() for char in answer):
            raise ValueError("Use calculated dashboard figures only")
        return {"text": answer}
    if op == "voice":
        response = service("polly").synthesize_speech(Text=text, VoiceId="Aditi", OutputFormat="mp3")
        with closing(response["AudioStream"]) as stream:
            return {"audio": base64.b64encode(stream.read()).decode("ascii")}
    if op == "save":
        # Store only operator settings in a dedicated sandbox table, never sample records.
        key = str(uuid.uuid4())
        service("dynamodb").put_item(TableName=os.environ["SIM_TABLE"], Item={
            "scenario_id": {"S": key}, "created": {"S": datetime.now(timezone.utc).isoformat()},
            "days": {"N": str(days)}, "usage": {"N": str(usage)}, "capacity": {"N": str(capacity)},
            "depot": {"S": depot}})
        return {"text": "Saved simulation settings " + key}
    if op == "alert" and event.get("confirm") is True:
        service("sns").publish(TopicArn=os.environ["SIM_TOPIC"], Subject="DefenSight TEST ONLY", Message=text)
        return {"text": "Exercise notification accepted by SNS."}
    raise ValueError("Confirmation required")

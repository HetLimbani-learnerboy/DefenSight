"""Run from repository root using the backend environment."""
import os
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from botocore.exceptions import BotoCoreError, ClientError

artifact = Path(__file__).resolve().parents[1] / ".aws-sam/build/WinterSimulation"
if not (artifact / "scenario.py").is_file():
    raise RuntimeError("Build infrastructure/simulation.yaml with SAM CLI first")
sys.path.insert(0, str(artifact))
from scenario import handler

origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST"], allow_headers=["Content-Type"])


@app.post("/scenario")
def run(event: dict, request: Request):
    if request.headers.get("origin") not in origins or request.headers.get("content-type") != "application/json":
        raise HTTPException(403)
    try:
        result = handler(event, None)
        if event["action"] == "check" and "alert" in result["enabled"]:
            result["topic"] = os.environ["SIM_TOPIC"].split(":")[-1]
        return result
    except (ValueError, KeyError, TypeError, IndexError):
        raise HTTPException(400, "Invalid scenario or disabled integration")
    except (ClientError, BotoCoreError):
        raise HTTPException(502, "Check AWS region, permissions and sandbox session")

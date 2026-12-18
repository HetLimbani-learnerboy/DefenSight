# DefenSight

**[Read the full project explanation](docs/PROJECT-OVERVIEW.md)** — problem statement, original DefenceSphere AI idea, solution, feature list, user journey, flow diagrams and a worked example.

**[Start here — current features, code map and walkthrough](docs/START-HERE.md)** · [Contributor and agent guide](AGENTS.md) · [API examples](docs/API-EXAMPLES.md)

[Interactive wireframes](docs/wireframes.html) · [Design system and screen gallery](docs/DESIGN.md)

[Winter Hacks product scope, feature evaluation and UX flow](docs/PRODUCT-FLOW.md)

AI-powered incident intelligence, equipment and inventory management, predictive maintenance, and resource optimization.

## Stack
- Frontend: React, TypeScript, Vite, Tailwind-ready CSS, CesiumJS
- Backend: Python, FastAPI, Pydantic, boto3, Mangum
- AWS: Lambda, API Gateway, DynamoDB, S3, Cognito integration point, SAM
- ML/optimization: scikit-learn, pandas, OR-Tools (optional dependencies)

## Project structure
```text
DefenSight/
├── frontend/                 # React + TypeScript + CesiumJS
├── backend/                  # FastAPI application
│   ├── app/
│   │   ├── api/routes/        # REST endpoints
│   │   ├── core/              # settings and AWS clients
│   │   ├── models/            # Pydantic schemas
│   │   ├── repositories/      # DynamoDB/local repository layer
│   │   ├── services/          # business logic
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── infrastructure/
│   └── template.yaml         # AWS SAM infrastructure
├── sample-data/
└── docs/
```

## 1. Prerequisites
- Node.js 24 recommended for the app and built-in inventory test runner
- Python 3.11+
- Git
- AWS CLI v2 and AWS SAM CLI for deployment only. Docker is useful for SAM testing.

## 2. Run locally

### Backend
```bash
cd backend
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

python -m pip install -r requirements-dev.txt
python -c "from app.core.config import settings; settings.storage_mode='memory'; import app.seed, uvicorn; uvicorn.run('app.main:app', host='127.0.0.1', port=8000)"
```
API docs: http://localhost:8000/docs

This command loads the fictional fixtures inside the server process. No AWS account is needed. Restarting resets in-memory records. Running the seed module in another terminal cannot populate an already running in-memory API. For an empty development server with automatic reload, run `python -m uvicorn app.main:app --reload --port 8000` with memory storage.

### Frontend
In another terminal:
```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```
Open the Vite URL printed in the terminal. Vite forwards `/api/` requests to `http://127.0.0.1:8000`. Leave `VITE_API_BASE_URL` unset to use this proxy.

### 3D India map
The frontend opens on the winter relief dashboard. Use **Try sample** for the fictional shelter scenario. If all API reads fail on startup, the dashboard labels the offline sample automatically. Refresh to reconnect. API mode displays stock below warehouse minimums. Only the sample includes the three-day demand projection.

Choose **Incident intelligence** for the interactive Cesium globe centered on India, or **Review incident** to open the highest-severity pending incident. OpenStreetMap provides the base map and location search. Map attribution is shown in the viewer. Search requests use the public Nominatim service and are throttled to respect its usage policy.

Cesium ion is optional. Add a Cesium ion access token to `frontend/.env` as `VITE_CESIUM_ION_TOKEN` to enable the World Terrain and OSM 3D Buildings layer controls. Without a token, the map remains usable with an ellipsoid globe and OpenStreetMap imagery. Never commit a real token.

### Incident registration and review
Use **Register incident** to enter decimal coordinates or **Use coordinates** to prefill the map center. Select an incident from the register or a marker. **Record assessment** saves a manual finding and sets the status to under review or verified. Replay the timeline to inspect earlier findings without changing the current status. Older records may have no history. Area overlays remain illustrative.

The API accepts `POST /api/incidents/{incident_id}/assessments` with `assessment_status`, `note` and the latest `revision` (default 0). An outdated revision returns 409. Refresh the record and review intervening changes before saving again. Local API data lasts until the backend restarts. Sample mode is isolated and clears on browser reload. Authentication and reviewer permissions are still pending, so use fictional data only.

## 3. AWS setup

### Configure credentials
```bash
aws configure
aws sts get-caller-identity
```
Use an IAM identity with permissions limited to the resources needed for this project. Do not commit AWS access keys.

### Deploy with SAM
From the project root:
```bash
sam build --template-file infrastructure/template.yaml
sam deploy --guided --template-file .aws-sam/build/template.yaml
```
Choose a unique S3 bucket name if prompted. Review the generated changeset and estimated charges before confirming.

The SAM template creates:
- API Gateway HTTP API
- Lambda function running FastAPI through Mangum
- DynamoDB tables for incidents, equipment, inventory, and audit events
- S3 bucket for uploaded attachments/reports

AWS services can incur charges. Set an AWS Budget and billing alerts before deployment. Remove resources when finished:
```bash
sam delete --stack-name defensight-dev
```
Use the actual stack name you selected.

### Connect frontend to deployed API
Set `VITE_API_BASE_URL` in `frontend/.env` to the API URL printed by SAM deployment, then restart Vite.

## 4. Data and storage modes
- `STORAGE_MODE=memory` (default): quick local demo, data resets when backend restarts.
- `STORAGE_MODE=aws`: use DynamoDB tables provisioned by SAM. Set table names from stack outputs/environment variables and configure AWS credentials/role.

The repository layer is intentionally small and easy to extend. The sample code implements DynamoDB persistence for the core records and falls back to in-memory mode locally.

## 5. Main API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET/POST | `/api/incidents` | List/create incidents |
| GET | `/api/incidents/{id}` | Incident details |
| POST | `/api/incidents/{id}/assessments` | Append a timestamped manual finding with a revision check |
| GET/POST | `/api/equipment` | List/register equipment |
| GET/POST | `/api/inventory` | List/create inventory stock |
| POST | `/api/predictions/maintenance` | Demo maintenance risk prediction |
| POST | `/api/predictions/shortage` | Demo shortage estimate |
| POST | `/api/optimization/recommend` | Recommend stock transfer |
| GET | `/api/reports/summary` | Dashboard report |
| GET | `/api/audit` | Audit history |

Interactive API documentation is available at `/docs`.

## 6. Build order
1. Run the backend and frontend locally.
2. Test API calls in `/docs`.
3. Replace in-memory demo data with DynamoDB mode.
4. Deploy the SAM stack.
5. Connect Cognito authentication and enforce authorization in backend routes.
6. Add S3 presigned upload/download flows.
7. Replace demo prediction logic with a trained and evaluated model.
8. Validate optional Cesium layers and incident history in the deployment environment.
9. Add QR scanning and PDF report generation.

## Security and scope
Use fictional incident scenarios and synthetic equipment/logistics data for the hackathon. Do not upload classified, sensitive, or real operational defence information. Treat AI outputs as advisory and require authorized human review. Never expose secrets or AWS credentials in frontend code.

## Notes
This is a runnable starter scaffold, not a production-certified defence system. The prediction and optimization endpoints contain transparent demo logic and must be replaced with validated models and constraints before real-world use.

# API examples

Run the backend locally, then use `http://localhost:8000/docs`.

[Local setup](../README.md#2-run-locally) · [Implementation map](START-HERE.md#implementation-map). Examples use Bash. POST requests create records or audit events. Use an isolated demo session to avoid duplicating seeded stock.

## Create an incident
```bash
curl -X POST http://localhost:8000/api/incidents \
  -H "Content-Type: application/json" \
  -d '{"title":"Demo infrastructure assessment","category":"Infrastructure","description":"Synthetic demo only","latitude":23.0225,"longitude":72.5714,"severity":"high","assessment_status":"under_review"}'
```

## Record an assessment
Replace INCIDENT_ID with the ID returned at registration. Use the latest revision or zero when absent. A stale revision returns 409. Read the incident again before resubmitting.

```bash
curl -X POST http://localhost:8000/api/incidents/INCIDENT_ID/assessments \
  -H "Content-Type: application/json" \
  -d '{"assessment_status":"verified","note":"Fictional shelter inspection completed","revision":0}'
```

## Register equipment
```bash
curl -X POST http://localhost:8000/api/equipment \
  -H "Content-Type: application/json" \
  -d '{"name":"Generator Demo 01","category":"Power support","warehouse_id":"WH-A","condition":"healthy","health_score":92,"serial_number":"DEMO-001"}'
```

## Add inventory
```bash
curl -X POST http://localhost:8000/api/inventory \
  -H "Content-Type: application/json" \
  -d '{"warehouse_id":"WH-A","item_name":"Medical Kit","quantity":20,"minimum_stock":50}'
```

## Estimate a shortage
Expect 30 units of demand and 60 units of recommended replenishment. The target for transfer review is 80 units. The estimate writes an audit entry and leaves stock unchanged.

```bash
curl -X POST http://localhost:8000/api/predictions/shortage \
  -H "Content-Type: application/json" \
  -d '{"item_name":"Medical Kit","current_stock":20,"minimum_stock":50,"average_daily_use":10,"lead_time_days":3}'
```

## Get a maintenance estimate
```bash
curl -X POST http://localhost:8000/api/predictions/maintenance \
  -H "Content-Type: application/json" \
  -d '{"equipment_id":"demo-equipment-1","health_score":43,"operating_hours":1200}'
```

## Recommend a transfer
```bash
curl -X POST http://localhost:8000/api/optimization/recommend \
  -H "Content-Type: application/json" \
  -d '{"item_name":"Medical Kit","source_warehouse":"WH-B","destination_warehouse":"WH-A","source_quantity":150,"destination_quantity":20,"destination_required":80,"minimum_reserve":40,"transport_capacity":100}'
```

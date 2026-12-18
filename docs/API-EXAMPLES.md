# API examples

Run the backend locally, then use `http://localhost:8000/docs`.

## Create an incident
```bash
curl -X POST http://localhost:8000/api/incidents \
  -H "Content-Type: application/json" \
  -d '{"title":"Demo infrastructure assessment","category":"Infrastructure","description":"Synthetic demo only","latitude":23.0225,"longitude":72.5714,"severity":"high","assessment_status":"under_review"}'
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

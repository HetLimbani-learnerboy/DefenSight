# Winter supply simulation

Open http://localhost:5173/#simulation and select **Fly in**. Start playback, simulate a WH-B closure and check that WH-C replaces WH-B and playback resets. At 5 days, 10 kits per day and capacity 90, the 80-kit requirement exceeds WH-C surplus by 20. Reopen WH-B to see why its larger surplus can outweigh the longer drive. A closure disables a depot in this exercise. It does not describe a real road or edit a map.

The two bundled example paths in frontend/src/simulation/B.json and C.json come from the [OSRM driving API](https://project-osrm.org/docs/v26.5.0/http) using [OpenStreetMap data](https://www.openstreetmap.org/copyright) under ODbL. They contain simplified longitude/latitude geometry, metres and seconds. The depot locations are fictional. Motion follows distance at uniform speed. Road estimates exclude dispatch time, queues and weather. Set total lead time manually. Ranking minimizes the reserve gap first, then snapshot travel time. Choosing an AWS alternative changes the displayed path, while ranking still uses the snapshots.

**Check weather** reads [Open-Meteo](https://open-meteo.com/en/docs) at the fictional shelter, with local IST timestamps. Snowfall or forecast visibility below 1 km prompts a manual stress test. This demo threshold has no operational authority. Manual snow is cosmetic. Weather and map tiles need internet. Forecast math, simulated closures, bundled paths and local presets are independent of the inventory API. Browser speech depends on installed voices. Presets save only depot, days, usage and capacity, scoped to this browser origin.

## Optional map layers

Satellite is the default. The browser initially displays NASA GIBS Blue Marble and attempts to upgrade to Sentinel-2 if the configured ion token can read asset 3954. Enable World Terrain asset 1 for elevation. Refresh after changing token permissions. For temporary AWS access, append a separate [defensight-workshop] profile in the user AWS credentials file outside the project. Keep all three session fields out of Vite and Git.

Set VITE_CESIUM_ION_TOKEN for World Terrain or VITE_GOOGLE_MAPS_KEY for Google Map Tiles API in frontend/.env and restart Vite. All VITE_ values are public, including through a tunnel. Use only restricted browser tokens with explicit origin and API limits, scoped quotas and billing controls. Never place AWS credentials in frontend files. Check [Google coverage](https://developers.google.com/maps/documentation/javascript/3d/coverage) before recording. The default map needs neither token. Selecting a configured layer can consume quota.

## Local AWS demonstration

[Winter Hacks](https://www.wemakedevs.org/aws/winter) lists AWS SAM CLI and links to [Builder Center workshops](https://builder.aws.com/build/workshops). Check sandbox service permissions and expiry before use. The following commands run from the repository root with Python 3.13, backend dependencies and SAM CLI installed. The temporary SAM executable used on this Windows machine is under $env:TEMP/defensight-sam-tools/Scripts/sam.exe.

~~~powershell
$env:SAM_CLI_TELEMETRY = "0"
sam build -t infrastructure/simulation.yaml
backend/.venv/Scripts/python.exe -m uvicorn infrastructure.local_sim:app --host 127.0.0.1 --port 8011
~~~

On localhost port 5173 use **Check SAM build**. Show the successful build and corresponding browser result in the demo. The loopback adapter loads .aws-sam/build/WinterSimulation/scenario.py, runs its handler in Python and compares required, early and vehicle quantities. This is local SAM packaging and a local Python invocation. No Docker Lambda emulation or cloud deployment has been verified. Rebuild and restart this helper after editing the handler. The existing inventory server remains independent. Never forward port 8011 through a tunnel.

## Optional AWS sandbox

For the verified workshop session, set AWS_PROFILE=defensight-workshop, SIM_REGION=us-west-2 and SIM_MODEL=openai.gpt-oss-120b-1:0 in the helper process before launch. Use Check SAM build then choose GPT-OSS 120B (default), Nova Pro (US cross-region inference) or DeepSeek V3.2 and click Bedrock briefing on localhost. Temporary credentials expire. Location, Polly, DynamoDB and SNS were denied during verification.

Leave all SIM_ variables unset for the free demo. To use an authorized sandbox, configure a local SDK profile with temporary credentials if supported. Set AWS_PROFILE to that profile and SIM_REGION to its allowed region (default us-west-2) in the helper terminal. Configure only the desired settings below before starting the helper. Restart the helper after changing its environment. The SAM template creates no public endpoints and grants no extra service permissions. No deployment is required.

| Helper environment | Function | Required permission |
| --- | --- | --- |
| SIM_LOCATION=1 | Fetch car route and optional alternative for the selected depot | geo-routes:CalculateRoutes |
| SIM_MODEL set to an available Converse model ID | Draft an explanation from the computed figures | bedrock:InvokeModel |
| SIM_POLLY=1 | Produce an MP3 from the deterministic briefing | polly:SynthesizeSpeech |
| SIM_TABLE set to a dedicated presets table with string partition key scenario_id and no sort key | Save exercise settings only | dynamodb:PutItem |
| SIM_TOPIC set to a dedicated test SNS topic ARN | Send an exercise message after confirmation to all subscribers | sns:Publish |

These actions can cost money. Grant only the required permissions on the intended resources. Do not point the exercise at production tables or real alert channels. The operator helper is designed for a trusted single-user local machine. The public simulation has no access to these buttons. AWS actions require an explicit click after a successful local check. No simulation writes are submitted to the application inventory, incident or audit endpoints.

## Checks

From the repository root run backend/.venv/Scripts/python.exe -m pytest -q infrastructure/test_simulation.py. These tests use fakes for cloud calls. From frontend run npm run build and node --test src/inventory/stock.test.mjs src/simulation/forecast.test.mjs. At phone and desktop widths verify the map, credits, closure, playback and weather failure state. Verify any configured cloud provider separately before describing it as live.

### Crisis drill
Open Simulation and choose **Run Crisis Demo**. The fictional snow zone closes WH-B immediately. Review the recovery advisor, select WH-C priority or routine, and approve dispatch. Try “pause”, “jump to hour 12” and “resume” using text or browser speech recognition where available. Download the text report with Report. Reset returns to planning. Exit restores normal simulation settings.

Crisis.tsx runs a separate 24-hour exercise. impact.ts models continuous use of 20 kits per 18 hours and a single 60-kit delivery. The two truck models use exaggerated sizes and spacing. The red closure and storm footprint are illustrative. Drive snapshots exclude assumed winter delays. No inventory writes occur. The local recovery action uses the configured Bedrock model for qualitative comparisons. Responses containing digits are rejected to keep numerical forecasts in the calculator. Public links and unavailable models use the local comparison. Test with node --test src/simulation/impact.test.mjs from frontend.

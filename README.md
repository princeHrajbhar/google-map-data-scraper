# Google Maps Scraper

Streamlit is the public frontend for this project. The Render service starts
`streamlit_app.py` at the site root; the FastAPI app is not the Render entry
point.

## Deploy on Render

### Update an existing web service

If the service root displays `{"message":"Welcome to this project"}`, it is
still starting FastAPI. A manually created Render service does not pick up
`render.yaml` settings just because the file was added to the repository.

In the existing service's **Settings > Build & Deploy**, set:

- **Root Directory** to the folder containing `streamlit_app.py` and
  `requirements.txt` (leave it blank when that folder is the repository root).
- **Build Command** to
  `pip install -r requirements.txt && python -m playwright install --with-deps chromium`
- **Start Command** to
  `streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true --browser.gatherUsageStats false`

Save the changes and trigger a new deploy. The existing public URL will then
serve the Streamlit dashboard at `/`. Do not use `uvicorn main:app` as the
start command; that launches the FastAPI JSON response instead.

### Create a new service with the Blueprint

1. Push this project folder to a Git provider connected to Render.
2. In Render, choose **New > Blueprint** and connect the repository containing
   `render.yaml`.
3. Review the `maps-intelligence-dashboard` web service and deploy it on the
   Free plan.
4. Open the public `https://<service-name>.onrender.com` URL shown by Render.
   The Streamlit dashboard is served at `/`.

The Blueprint installs the Python dependencies and Playwright's Chromium
browser, starts Streamlit on Render's assigned `$PORT`, and configures a
Streamlit health check.

## Run locally

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run streamlit_app.py
```

## Free-plan notes

- Free web services spin down after 15 minutes without traffic. The first
  request after a spin-down can take about a minute while the service starts.
- The free service has ephemeral storage. Scraped JSON files under `data/` can
  be lost when the service restarts, spins down, or redeploys.
- Chromium scraping is resource-intensive. Keep result count and parallel
  workers modest on the Free instance.

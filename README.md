# DemandCast - AI-Driven Demand Forecasting Prototype

DemandCast is a FastAPI + React prototype that forecasts product demand, simulates supply disruptions, and shows business impact. It supports multi-product CSV uploads, per-product model training, 30-day forecasts with uncertainty bounds, and stockout simulation. The UI is designed for pitch demos with a clean dashboard flow.

## Features
- CSV upload for sales history (multi-product)
- Per-product training with TimeSeriesSplit and MLflow logging
- 30-day iterative forecasts with lower/upper bounds
- SHAP-based reason text (best-effort)
- Disruption simulation: stockout day + revenue loss
- Inventory persistence (per product)
- Dashboard UI with tabs and charts

## Project Structure
- app/ - FastAPI backend
- frontend/ - Vite + React frontend
- requirements.txt - backend dependencies
- docker-compose.yml - local container stack (SQLite)

## Prerequisites
- Python 3.12
- Node.js 20+
- (Optional) Docker Desktop

## Backend Setup (Local)
1) Create and activate a venv
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2) Install dependencies
```
pip install -r requirements.txt
```

3) Run the API
```
python -m uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

## Frontend Setup (Local)
1) Install dependencies
```
cd frontend
npm install
```

2) Run the dev server
```
npm run dev
```

Frontend: http://127.0.0.1:5173

Optional: set API base URL
```
$env:VITE_API_URL="http://127.0.0.1:8000/api"
```

## Environment Variables
Copy `.env.example` to `.env` if needed and edit values:
- DATABASE_URL (default SQLite)
- JWT_SECRET_KEY
- CORS_ORIGINS
- MLFLOW_TRACKING_URI

Frontend:
- VITE_API_URL (default http://127.0.0.1:8000/api)

## CSV Format
Required columns:
- date (YYYY-MM-DD)
- product_id
- product_name
- units_sold (int)
- unit_price (float)

Example:
```
date,product_id,product_name,units_sold,unit_price
2024-01-01,PROD_001,Widget,32,1499.0
```

## API Flow (Quick Test)
1) Register and login to get a token
- POST /api/register
- POST /api/login

2) Upload sales CSV
- POST /api/upload

3) Train model
- POST /api/train

4) Forecast (predict)
- POST /api/predict

5) Inventory
- PUT /api/inventory/{product_id}

6) Simulate disruption
- POST /api/simulate

## Docker (Local)
If Docker is installed:
```
docker compose up --build
```
- Frontend: http://localhost:5173
- Backend: http://localhost:8000/docs

Note: Docker uses SQLite by default in docker-compose.yml.

### Docker Pull (Prebuilt Images)
If you want to pull the published images instead of building locally:
```
docker pull raheelizaz/demandcast-api:latest
docker pull raheelizaz/demandcast-frontend:latest
```

Then run them:
```
docker run -d --name demandcast-api -p 8000:8000 raheelizaz/demandcast-api:latest
docker run -d --name demandcast-frontend -p 5173:5173 -e VITE_API_URL=http://localhost:8000/api raheelizaz/demandcast-frontend:latest
```

Open:
- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs

## Deploy: Railway (Backend) + Netlify (Frontend)
### Railway (Backend)
1) Push repo to GitHub
2) Railway -> New Project -> Deploy from GitHub
3) Add Postgres (recommended for cloud persistence)
4) Set env vars:
   - DATABASE_URL (from Railway Postgres)
   - JWT_SECRET_KEY
   - JWT_ALGORITHM=HS256
   - JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
   - CORS_ORIGINS=https://YOUR_NETLIFY_SITE.netlify.app
   - MLFLOW_TRACKING_URI=file:./mlruns
5) Start command:
```
python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### Netlify (Frontend)
1) New site -> Import from Git
2) Base directory: frontend
3) Build command: npm run build
4) Publish directory: dist
5) Set env var:
   - VITE_API_URL=https://YOUR_RAILWAY_BACKEND/api

## Notes
- SQLite is fine for local demo; use Postgres in the cloud.
- SHAP reason text is best-effort and can show "unavailable" if SHAP fails.

## License
Prototype for demo use.

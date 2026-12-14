<<<<<<< HEAD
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
=======
# AI-Driven-Demand-Forcasting-AI-ML
DemandCast - AI-Driven Demand Forecasting Prototype

# 📊 DemandCast – AI-Driven Demand Forecasting

## 🚀 Project Overview

**DemandCast** is an AI-Driven Demand Forecasting prototype developed using FastAPI and React. It helps businesses forecast future product demand, simulate supply chain disruptions, and analyze their potential business impact.

The system supports multi-product CSV uploads, individual product model training, 30-day demand forecasting with uncertainty bounds, and stockout simulations to estimate potential revenue loss.

DemandCast provides an interactive dashboard with charts and tabs to help businesses understand demand patterns, manage inventory, and make data-driven decisions.

## ✨ Key Features

- **Multi-Product CSV Upload:** Upload historical sales data for multiple products.
- **Individual Model Training:** Train separate forecasting models for each product.
- **30-Day Demand Forecasting:** Generate future demand predictions with lower and upper uncertainty bounds.
- **Time-Series Validation:** Use TimeSeriesSplit for model validation.
- **MLflow Integration:** Track model training and experiments.
- **SHAP Explainability:** Generate best-effort explanations for forecasting results.
- **Supply Disruption Simulation:** Simulate stockout scenarios and identify stockout days.
- **Revenue Loss Estimation:** Analyze the potential financial impact of supply disruptions.
- **Inventory Management:** Maintain inventory information for individual products.
- **Interactive Dashboard:** Visualize forecasts, inventory, and business impact through charts and tabs.

## 🛠️ Technologies Used

### Backend
- Python 3.12
- FastAPI
- Uvicorn
- SQLite

### Frontend
- React
- Vite
- JavaScript

### Machine Learning & Analytics
- TimeSeriesSplit
- MLflow
- SHAP
- Demand Forecasting

### DevOps & Deployment
- Docker
- Docker Compose
- Railway
- Netlify

## 📂 Project Structure

```text
AI-Driven-Demand-Forcasting/
│
├── app/
│   └── FastAPI Backend
│
├── frontend/
│   └── React + Vite Frontend
│
├── requirements.txt
├── docker-compose.yml
├── .env.example
└── README.md
```

## 📋 Prerequisites

Before running the project, make sure you have installed:

- Python 3.12
- Node.js 20+
- npm
- Git
- Docker Desktop (Optional)

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/romanvistro81-ops/AI-Driven-Demand-Forcasting.git
```

Navigate to the project directory:

```bash
cd AI-Driven-Demand-Forcasting
```

### 2. Backend Setup

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```bash
.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Start the FastAPI backend:

```bash
python -m uvicorn app.main:app --reload
```

**Backend URL:**

http://127.0.0.1:8000

**API Documentation:**

http://127.0.0.1:8000/docs

### 3. Frontend Setup

Navigate to the frontend directory:

```bash
cd frontend
```

Install frontend dependencies:

```bash
npm install
```

Start the React development server:

```bash
npm run dev
```

**Frontend URL:**

http://127.0.0.1:5173

### 4. Environment Variables

Copy `.env.example` to `.env` and configure the required variables:

```env
DATABASE_URL=sqlite:///./demandcast.db
JWT_SECRET_KEY=your_secret_key
CORS_ORIGINS=http://localhost:5173
MLFLOW_TRACKING_URI=file:./mlruns
```

Frontend environment variable:

```env
VITE_API_URL=http://
>>>>>>> 5a3660d71567240567e22d72febbccd7567451e9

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

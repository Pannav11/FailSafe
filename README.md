# 🛡️ FAILSAFE — Student Risk Intelligence Platform

An AI-powered early-warning system that predicts at-risk students using **XGBoost ML**, explains predictions with **SHAP**, and auto-generates personalised **intervention plans** — all accessible through a premium dark-themed **React dashboard**.

![Dashboard](docs/dashboard.png)

---

## 🎯 What It Does

| Feature | Description |
|---------|-------------|
| **Risk Prediction** | Trained XGBoost model predicts student failure risk from demographic & behavioral data |
| **SHAP Explainability** | Every prediction comes with per-student SHAP waterfall explanations |
| **Auto-Interventions** | Rule engine maps top risk factors → actionable support strategies |
| **Interactive Dashboard** | Live charts, risk distribution, global SHAP rankings |
| **Student Management** | Bulk CSV upload, search, filter by risk level |
| **Intervention Tracker** | Faculty can apply, complete, or dismiss suggested interventions |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                   React Frontend                     │
│  (Vite + React 19 + Recharts + React Router)         │
│  Login │ Dashboard │ Students │ Upload │ Interventions│
└─────────────────┬───────────────────────────────────┘
                  │ REST API (JWT Auth)
┌─────────────────▼───────────────────────────────────┐
│                  FastAPI Backend                      │
│  Auth │ Students │ Predictions │ Interventions │ Dashboard│
│              ┌──────────┐  ┌─────────────┐           │
│              │ ML Engine │  │ Rule Engine  │           │
│              │ (XGBoost) │  │(Interventions)│          │
│              │ + SHAP    │  │              │           │
│              └──────────┘  └─────────────┘           │
└─────────────────┬───────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────┐
│            SQLite / PostgreSQL Database               │
│     Users │ Students │ Predictions │ Interventions    │
└─────────────────────────────────────────────────────┘
```

---

## 📊 ML Model Performance

| Metric | XGBoost | Logistic Regression |
|--------|:-------:|:-------------------:|
| Accuracy | **72.7%** | 70.3% |
| ROC-AUC (CV) | **71.5%** | 71.0% |
| F1-Score | **44.7%** | 43.6% |
| Recall (At-Risk) | 50.0% | 52.2% |

> **Note**: Model trained **without grade data** (G1/G2/G3 removed) — predictions are based purely on demographic & behavioral features to enable early-semester intervention.

### Top Risk Factors (SHAP)
1. **failures** — Past class failures (#1 predictor)
2. **absences** — School absenteeism
3. **school** — Which school attended
4. **paid** — Extra paid classes
5. **goout** — Going out frequency

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+ & npm

### 1. Clone & Setup

```bash
git clone <repo-url>
cd failsafe
```

### 2. Train the ML Model (one-time)

```bash
cd ml/src
pip install -r ../requirements.txt
python preprocess.py
python train.py
python predict.py
```

### 3. Start the Backend

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000 --reload
```

Backend runs at http://localhost:8000 — Swagger docs at http://localhost:8000/docs

### 4. Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at http://localhost:5173

### 5. First Use
1. Open http://localhost:5173
2. Click **Register** → create an account
3. Go to **Upload CSV** → upload `ml/data/raw/student-mat.csv`
4. Go to **Students** → click **Run Predictions**
5. Explore the **Dashboard**, click students to see SHAP explanations

---

## 🐳 Docker Deployment

```bash
# Build and start all services
docker-compose up --build -d

# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
# Docs:     http://localhost:8000/docs
```

---

## 📁 Project Structure

```
failsafe/
├── ml/                          # Phase 1: ML Pipeline
│   ├── data/raw/                # UCI dataset (student-mat.csv, student-por.csv)
│   ├── data/processed/          # Train/test splits
│   ├── models/                  # Trained model + artifacts
│   ├── plots/                   # SHAP & evaluation plots
│   ├── src/
│   │   ├── preprocess.py        # Data cleaning & feature engineering
│   │   ├── train.py             # Model training (LR + XGBoost)
│   │   ├── predict.py           # SHAP explainability
│   │   └── interventions.py     # Rule-based intervention engine
│   └── requirements.txt
│
├── backend/                     # Phase 2: FastAPI Backend
│   ├── app/
│   │   ├── core/                # Config, security (JWT)
│   │   ├── db/                  # SQLAlchemy engine, session
│   │   ├── models/              # User, Student, Prediction, Intervention
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── services/            # ML service, analytics, interventions
│   │   ├── api/v1/routes/       # Auth, Students, Predictions, etc.
│   │   └── main.py              # FastAPI app entry point
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                    # Phase 3: React Dashboard
│   ├── src/
│   │   ├── components/          # Sidebar, ErrorBoundary
│   │   ├── context/             # AuthContext (JWT state)
│   │   ├── pages/               # Login, Dashboard, Students, etc.
│   │   ├── services/            # Axios API client
│   │   ├── index.css            # Design system
│   │   ├── App.jsx              # Root with routing
│   │   └── main.jsx             # Entry point
│   ├── nginx.conf               # Production nginx config
│   └── Dockerfile
│
├── docker-compose.yml           # Phase 5: Container orchestration
└── README.md
```

---

## 🔌 API Reference

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login → JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET | `/api/v1/auth/me` | Current user profile |

### Students
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/students/upload` | Bulk CSV upload |
| GET | `/api/v1/students` | List (paginated, searchable) |
| GET | `/api/v1/students/{id}` | Student detail |
| PUT | `/api/v1/students/{id}` | Update student |
| DELETE | `/api/v1/students/{id}` | Delete student |

### Predictions
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/predictions/run` | Batch predictions + SHAP |
| GET | `/api/v1/predictions/{id}` | Latest prediction |
| GET | `/api/v1/predictions/{id}/history` | Prediction history |

### Interventions
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/interventions` | List all |
| GET | `/api/v1/interventions/student/{id}` | Per-student |
| PUT | `/api/v1/interventions/{id}/apply` | Mark applied |
| PUT | `/api/v1/interventions/{id}/complete` | Mark completed |
| PUT | `/api/v1/interventions/{id}/dismiss` | Dismiss |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/dashboard/overview` | Summary stats |
| GET | `/api/v1/dashboard/risk-distribution` | Risk level counts |
| GET | `/api/v1/dashboard/top-risk-factors` | Global SHAP |
| GET | `/api/v1/dashboard/intervention-stats` | Intervention rates |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **ML** | Python, XGBoost, SHAP, scikit-learn, pandas |
| **Backend** | FastAPI, SQLAlchemy, Pydantic, python-jose (JWT) |
| **Database** | SQLite (dev) / PostgreSQL (prod) |
| **Frontend** | React 19, Vite, Recharts, Axios, React Router |
| **Deployment** | Docker, Docker Compose, nginx |

---

## 📄 Dataset

UCI Student Performance Dataset — [Link](https://archive.ics.uci.edu/ml/datasets/student+performance)

- **1,044 students** (395 Math + 649 Portuguese)
- **33 features**: demographics, family, social, academic
- **Target**: `at_risk = 1` if final grade G3 < 10

---

## 📝 License

MIT License — see [LICENSE](LICENSE) for details.

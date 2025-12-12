# Tiky - Book Recommendation System

A book recommendation system using collaborative filtering, content-based filtering, and hybrid models with FastAPI backend and Next.js frontend.

## Prerequisites

-   Python 3.10.16
-   Node.js 16+
-   MongoDB running on localhost:27017
-   pnpm (or npm)

## Project Structure

```
Tiky/
├── backend/          # FastAPI backend
│   ├── api/          # API routes
│   ├── models/       # ML models
│   ├── data/         # Data processing
│   └── database/     # MongoDB connections
└── frontend/         # Next.js frontend
    ├── app/          # Pages
    └── components/   # React components
```

## Backend Setup

1. Navigate to backend directory:

```bash
cd backend
```

2. Create virtual environment and install dependencies:

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. Start MongoDB service (ensure it's running on localhost:27017)

4. Load initial data:

```bash
python -m data.load_data
```

5. Train models:

```bash
python train_models.py --all
```

6. Start backend server:

```bash
uvicorn api.main:app --reload
```

Backend will be available at http://localhost:8000

## Frontend Setup

1. Navigate to frontend directory:

```bash
cd frontend
```

2. Install dependencies:

```bash
pnpm install
```

3. Start development server:

```bash
pnpm run dev
```

Frontend will be available at http://localhost:3000

## API Documentation

Once the backend is running, visit:

-   Swagger UI: http://localhost:8000/docs
-   ReDoc: http://localhost:8000/redoc

## Key Features

-   User-Based Collaborative Filtering
-   Item-Based Collaborative Filtering
-   Content-Based Filtering
-   Hybrid Recommendation Model
-   Real-time book search with AI-powered semantic search
-   User rating system
-   Analytics dashboard

## Configuration

The system uses default configuration values. To customize:

Create `.env` file in backend directory:

```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=tiky_db
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=http://localhost:3000
```

## Troubleshooting

**Backend won't start:**

-   Ensure MongoDB is running
-   Check Python version compatibility
-   Verify all dependencies are installed

**Frontend won't start:**

-   Clear node_modules and reinstall: `rm -rf node_modules && pnpm install`
-   Check Node.js version

**Models not loading:**

-   Ensure models are trained: `python train_models.py --all`
-   Check models/saved directory exists

## Development

Backend runs with hot reload enabled. Frontend has Next.js fast refresh.

Changes to models require retraining and backend restart.

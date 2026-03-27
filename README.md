# Agent Factory Project Scaffold

A production-ready scaffold for building and managing LLM-powered agents.

## Project Structure
- `backend/`: FastAPI application providing the Agent management API.
- `frontend/`: React (Vite) application for the user interface.

## Quick Start

### Backend
1. `cd backend`
2. `pip install -r requirements.txt`
3. `uvicorn app.main:app --reload` (Runs on http://localhost:8000)

### Frontend
1. `cd frontend`
2. `npm install`
3. `npm run dev` (Runs on http://localhost:5173)

## Environment Variables
Both backend and frontend require `.env` files. Template examples are provided in each directory as `.env.example`.
- Backend URL: `http://localhost:8000`
- Frontend URL: `http://localhost:5173`

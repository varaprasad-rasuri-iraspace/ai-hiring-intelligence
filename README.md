# AI Hiring Intelligence System

An AI-powered recruitment platform that evaluates candidates intelligently and transparently. Not a keyword matcher — a reasoning-based hiring intelligence engine.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Project Purpose](#2-project-purpose)
3. [Tech Stack](#3-tech-stack)
4. [Project Flow](#4-project-flow)
5. [Architecture](#5-architecture)
6. [Setup Instructions](#6-setup-instructions)
7. [Environment Configuration](#7-environment-configuration)
8. [Database Schema](#8-database-schema)
9. [API Endpoints](#9-api-endpoints)
10. [AI Agents](#10-ai-agents)
11. [Scoring System](#11-scoring-system)
12. [Usage Flow](#12-usage-flow)
13. [Deployment](#13-deployment)
14. [Development](#14-development)

---

## 1. Project Overview

**Project Name:** AI Hiring Intelligence System  
**Type:** Full-stack web application  
**Frontend:** Next.js 14 + React + TypeScript + Tailwind CSS  
**Backend:** Python 3.11 + FastAPI + SQLAlchemy  
**Database:** PostgreSQL (Supabase)  
**AI:** OpenAI GPT-4 via LangChain  
**Deployment:** Frontend on Vercel, Backend on Render

### Key Features
- 📝 **Job Analysis** - Intelligent extraction of requirements from job descriptions
- 📄 **Resume Parsing** - Extract structured data from PDF/DOCX resumes
- 🤖 **Multi-Agent Evaluation** - Parallel AI agents for comprehensive assessment
- 📊 **Explainable Rankings** - Clear justifications for candidate rankings
- 🔄 **Transferable Skills** - Identifies adjacent/transferable skills
- ⚠️ **Risk Analysis** - Flags hiring risks (short tenure, gaps, etc.)
- 🎯 **Interview Guidance** - AI-generated interview questions and focus areas

---

## 2. Project Purpose

### The Problem
Traditional ATS systems use keyword matching for candidate screening:
- ❌ Misses transferable skills
- ❌ Provides black-box scores with no explanation
- ❌ Doesn't identify hiring risks
- ❌ Requires manual interview preparation

### The Solution
This system uses AI agents to:
1. **Understand job requirements** - Extracts role, skills, experience from JD
2. **Parse resumes intelligently** - Extracts structured data from resumes
3. **Match candidates** - Scores based on skills, experience, and transferability
4. **Explain decisions** - Provides clear justifications for rankings
5. **Identify risks** - Flags potential hiring concerns
6. **Generate guidance** - Creates interview questions and focus areas

---

## 3. Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS |
| Backend | Python 3.11, FastAPI, SQLAlchemy |
| Database | PostgreSQL (Supabase) |
| ORM | SQLAlchemy with asyncpg |
| AI SDK | OpenAI Python SDK via LangChain |
| PDF Parsing | PyMuPDF (fitz) |
| DOCX Parsing | python-docx |
| Validation | Pydantic v2 |
| Async Server | Uvicorn |

---

## 4. Project Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER FLOW                                    │
└─────────────────────────────────────────────────────────────────────┘

1. CREATE JOB
   User submits job description
   ↓
   JobAnalysisAgent analyzes JD
   Extracts: role, skills, experience, seniority, domain
   ↓
   Job saved to database with is_analyzed=TRUE

2. UPLOAD RESUMES
   User uploads PDF/DOCX resumes
   ↓
   Parser extracts raw text from file
   ↓
   ResumeParsingAgent extracts structured data (name, email, skills, etc.)
   ↓
   Candidate record created and linked to job

3. EVALUATE CANDIDATES
   User clicks "Evaluate" on candidate(s)
   ↓
   Multiple AI agents run in parallel:
   - SkillsMatchAgent: Matches candidate skills to requirements
   - TransferableSkillsAgent: Identifies transferable/adjacent skills
   - ExperienceEvaluationAgent: Assesses experience quality
   - RiskAnalysisAgent: Identifies hiring risks
   ↓
   ScoringEngine calculates final score
   ↓
   Evaluation results saved to database

4. RANK CANDIDATES
   User clicks "Rank Candidates"
   ↓
   Gets all evaluated candidates for job
   ↓
   Sorts by score (descending)
   ↓
   Creates/updates rankings table
   ↓
   JustificationAgent generates explanations

5. VIEW RESULTS
   User views ranked candidates with:
   - Score and percentile
   - Strengths and weaknesses
   - Missing skills
   - Interview focus areas
   - Hiring recommendation
```

---

## 5. Architecture

### Project Structure
```
ai-hiring-intelligence/
├── backend/
│   ├── app/
│   │   ├── agents/           # AI agent implementations
│   │   │   ├── job_analysis_agent.py
│   │   │   ├── resume_agent.py
│   │   │   ├── skills_match_agent.py
│   │   │   ├── transferable_skills_agent.py
│   │   │   ├── experience_evaluation_agent.py
│   │   │   ├── risk_analysis_agent.py
│   │   │   ├── justification_agent.py
│   │   │   └── interview_guidance_agent.py
│   │   ├── api/              # FastAPI route handlers
│   │   │   ├── jobs.py
│   │   │   ├── resumes.py
│   │   │   ├── candidates.py
│   │   │   └── rankings.py
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── parsers/          # Resume file parsers
│   │   │   ├── base.py
│   │   │   ├── pdf_parser.py
│   │   │   └── docx_parser.py
│   │   ├── prompts/          # AI prompt templates
│   │   ├── schemas/          # Pydantic request/response models
│   │   ├── scoring/          # Scoring engine
│   │   ├── services/         # Business logic services
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── migrations/
│   │   └── schema_migration.sql
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx
│   │   │   └── jobs/[id]/
│   │   ├── services/
│   │   └── types/
│   └── package.json
└── docs/
    └── RAG.md
```

### Data Flow
```
Frontend (Next.js)
    ↓ HTTP requests
Backend (FastAPI)
    ↓
┌─────────────────────────────────────────────────┐
│                  API Layer                       │
│  jobs.py | resumes.py | candidates.py | etc.    │
└─────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────┐
│               Service Layer                      │
│  JobService | CandidateService | EvaluationService│
└─────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────┐
│              AI Agent Layer                      │
│  JobAnalysis | ResumeParsing | SkillsMatch | .. │
└─────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────┐
│              Database Layer                      │
│          SQLAlchemy + asyncpg + PostgreSQL       │
└─────────────────────────────────────────────────┘
```

---

## 6. Setup Instructions

### Prerequisites
1. Python 3.11+
2. Node.js 18+
3. PostgreSQL 14+ (via Supabase)
4. OpenAI API Key

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Copy environment file
copy .env.example .env
# Edit .env with your configuration

# Run the server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run the development server
npm run dev
```

The frontend will be available at:
- http://localhost:3000

### Database Setup (Supabase)

1. Go to https://supabase.com and create an account
2. Create a new project
3. Go to Settings → Database → Connection string
4. Copy the URI and modify:
   - Change port from `5432` to `6543` (for PgBouncer)
   - Add `+asyncpg` after `postgresql://`

---

## 7. Environment Configuration

### Backend (.env)

```env
# Database (Supabase with PgBouncer)
DATABASE_URL=postgresql+asyncpg://postgres:[PASSWORD]@aws-0-[REGION].pooler.supabase.com:6543/postgres

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4-turbo-preview

# Application
APP_ENV=development
DEBUG=true
```

### Frontend (.env.local)

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Production Environment Variables

**Render (Backend):**
- `DATABASE_URL` - Supabase connection string
- `OPENAI_API_KEY` - Your OpenAI API key
- `OPENAI_API_BASE` - https://api.openai.com/v1
- `OPENAI_MODEL` - gpt-4-turbo-preview
- `APP_ENV` - production
- `DEBUG` - false

**Vercel (Frontend):**
- `NEXT_PUBLIC_API_URL` - https://ai-hiring-api.onrender.com

---

## 8. Database Schema

### Tables

**jobs** - Job postings
```sql
id, title, description, raw_description, role, required_skills, 
optional_skills, experience_level, seniority, domain, is_analyzed, 
created_at, updated_at
```

**candidates** - Job applicants
```sql
id, job_id, name, email, phone, raw_resume_text, skills, 
years_experience, experience_details, education, certifications, 
is_parsed, parsing_confidence, created_at
```

**resumes** - Uploaded resume files
```sql
id, candidate_id, filename, original_filename, file_path, 
file_size, file_type, is_parsed, parse_error, created_at
```

**evaluations** - AI evaluation results
```sql
id, candidate_id, matched_skills, missing_skills, 
skills_match_percentage, experience_score, experience_analysis, 
risks, risk_score, strengths, weaknesses, reasoning, 
recommendation, interview_focus, suggested_questions, 
skills_score, project_score, domain_score, transferable_score, 
final_score, is_complete, evaluation_error, created_at
```

**rankings** - Candidate rankings per job
```sql
id, evaluation_id, job_id, candidate_id, rank, score, 
percentile, summary, created_at
```

---

## 9. API Endpoints

### Jobs (`/jobs`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/jobs/analyze` | Create and analyze job description |
| GET | `/jobs/` | List all jobs (with pagination) |
| GET | `/jobs/{job_id}` | Get job details |
| DELETE | `/jobs/{job_id}` | Delete a job |

### Resumes (`/resumes`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/resumes/upload?job_id={id}` | Upload and parse resume |
| GET | `/resumes/supported-formats` | Get supported file formats |

### Candidates (`/candidates`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/candidates/job/{job_id}` | List candidates for a job |
| GET | `/candidates/{candidate_id}` | Get candidate details |
| POST | `/candidates/{candidate_id}/evaluate` | Evaluate a candidate |
| DELETE | `/candidates/{candidate_id}` | Delete a candidate |

### Rankings (`/rankings`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/rankings/job/{job_id}` | Get rankings for a job |
| POST | `/rankings/job/{job_id}/rank` | Re-rank all candidates |
| GET | `/rankings/{candidate_id}` | Get ranking for candidate |

---

## 10. AI Agents

### System Architecture

```
Job Description + Resume(s)
         ↓
   Parser Layer (PDF/DOCX)
         ↓
   AI Evaluation Agents
   ├── JobAnalysisAgent
   ├── ResumeParsingAgent
   ├── SkillsMatchAgent
   ├── TransferableSkillsAgent
   ├── ExperienceEvaluationAgent
   ├── RiskAnalysisAgent
   ├── JustificationAgent
   └── InterviewGuidanceAgent
         ↓
    ScoringEngine
         ↓
  Candidate Ranking
```

### Agent Details

| Agent | Purpose |
|-------|---------|
| **JobAnalysisAgent** | Extracts role, skills, experience from job description |
| **ResumeParsingAgent** | Extracts candidate info from resumes |
| **SkillsMatchAgent** | Matches candidate skills to job requirements |
| **TransferableSkillsAgent** | Identifies transferable/adjacent skills |
| **ExperienceEvaluationAgent** | Assesses work experience quality |
| **RiskAnalysisAgent** | Identifies hiring risks |
| **JustificationAgent** | Explains ranking decisions |
| **InterviewGuidanceAgent** | Generates interview questions |

---

## 11. Scoring System

### Weights

| Category | Weight |
|----------|--------|
| Required Skills Match | 35% |
| Experience Relevance | 25% |
| Project Quality | 15% |
| Transferable Skills | 10% |
| Domain Match | 10% |
| Risk Penalty | -5% |

### Formula

```
Final Score = (S×0.35) + (E×0.25) + (P×0.15) + (T×0.10) + (D×0.10) - (R×0.05)
```

Where:
- S = Skills Match Score (35%)
- E = Experience Score (25%)
- P = Project Score (15%)
- T = Transferable Skills Score (10%)
- D = Domain Match Score (10%)
- R = Risk Penalty (up to -5%)

All component scores are normalized to 0–10. Final score is expressed as X/10.

---

## 12. Usage Flow

1. **Create a Job** - Submit a job description
2. **Analyze** - System extracts requirements
3. **Upload Resumes** - Upload candidate resumes (PDF/DOCX)
4. **Evaluate** - Run AI evaluation on candidates
5. **Rank** - Get ranked candidates with explanations
6. **Interview** - Get interview guidance

---

## 13. Deployment

### Backend (Render)

1. Create a `render.yaml` in backend folder (already configured)
2. Connect GitHub repository
3. Set environment variables:
   - `DATABASE_URL` - Supabase connection string
   - `OPENAI_API_KEY` - Your OpenAI API key
4. Deploy - API will be at `https://ai-hiring-api.onrender.com`

**Render Quick Reference:**
| Setting | Value |
|---------|-------|
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check | `/health` |

### Frontend (Vercel)

1. Connect your GitHub repo
2. Set Root Directory: `frontend`
3. Add environment variable:
   - `NEXT_PUBLIC_API_URL` = `https://ai-hiring-api.onrender.com`

---

## 14. Development

### Running Locally

**Backend:**
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm run dev
```

### Code Quality

```bash
# Backend
cd backend
ruff check .

# Frontend
cd frontend
npm run lint
```

---

## USP Summary

| Traditional ATS | This System |
|------------------|-------------|
| Keyword matching | Reasoning-based evaluation |
| Black-box scores | Explainable rankings |
| Rejects transferable skills | Detects adjacent skills |
| No risk analysis | Hiring risk flags |
| No interview prep | AI interview guidance |

---

## License

MIT
# RAG Knowledge Base - AI Hiring Intelligence System

This document contains domain knowledge used by the AI agents for enhanced candidate evaluation. It includes skill mappings, transferable skills, risk indicators, scoring criteria, and interview templates.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Project Purpose](#2-project-purpose)
3. [Project Flow](#3-project-flow)
4. [Architecture](#4-architecture)
5. [Database Schema](#5-database-schema)
6. [API Endpoints](#6-api-endpoints)
7. [AI Agents](#7-ai-agents)
8. [Skill Mappings](#8-skill-mappings)
9. [Transferable Skills](#9-transferable-skills)
10. [Experience Level Indicators](#10-experience-level-indicators)
11. [Risk Indicators](#11-risk-indicators)
12. [Scoring Criteria](#12-scoring-criteria)
13. [Interview Focus Areas](#13-interview-focus-areas)
14. [Justification Templates](#14-justification-templates)
15. [Role-Specific Criteria](#15-role-specific-criteria)

---

## 1. Project Overview

**Project Name:** AI Hiring Intelligence System  
**Type:** Full-stack web application (Next.js frontend + FastAPI backend)  
**Purpose:** AI-powered recruitment platform for intelligent candidate evaluation and ranking  
**Deployment:** Frontend on Vercel, Backend on Render, Database on Supabase (PostgreSQL)

### Key Features
- Job description analysis and understanding
- Resume parsing (PDF, DOCX formats)
- Multi-agent candidate evaluation
- Explainable ranking with justifications
- Transferable skills detection
- Hiring risk analysis
- Interview guidance generation

---

## 2. Project Purpose

### Problem Solved
Traditional ATS systems use keyword matching for candidate screening, which:
- Misses transferable skills
- Provides black-box scores with no explanation
- Doesn't identify hiring risks
- Requires manual interview preparation

### Solution
This system uses AI agents to:
1. **Understand job requirements** - Extracts role, skills, experience from JD
2. **Parse resumes intelligently** - Extracts structured data from resumes
3. **Match candidates** - Scores based on skills, experience, and transferability
4. **Explain decisions** - Provides clear justifications for rankings
5. **Identify risks** - Flags potential hiring concerns
6. **Generate guidance** - Creates interview questions and focus areas

---

## 3. Project Flow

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

## 4. Architecture

### Tech Stack
| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS |
| Backend | Python 3.11, FastAPI, SQLAlchemy |
| Database | PostgreSQL (Supabase) |
| AI | OpenAI GPT-4 via LangChain |
| Parsing | PyMuPDF (PDF), python-docx (DOCX) |
| Deployment | Vercel (FE), Render (BE) |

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
│   │   │   ├── jobs.py       # /jobs endpoints
│   │   │   ├── resumes.py    # /resumes endpoints
│   │   │   ├── candidates.py # /candidates endpoints
│   │   │   └── rankings.py   # /rankings endpoints
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── parsers/          # Resume file parsers
│   │   │   ├── base.py       # Parser interface
│   │   │   ├── pdf_parser.py
│   │   │   └── docx_parser.py
│   │   ├── prompts/          # AI prompt templates
│   │   ├── schemas/          # Pydantic request/response models
│   │   ├── scoring/          # Scoring engine
│   │   ├── services/         # Business logic services
│   │   ├── config.py         # Environment configuration
│   │   ├── database.py       # Database connection
│   │   └── main.py           # FastAPI app entry point
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/              # Next.js pages (app router)
│   │   │   ├── page.tsx      # Home (jobs list)
│   │   │   └── jobs/[id]/    # Job detail pages
│   │   ├── services/         # API client
│   │   └── types/            # TypeScript interfaces
│   └── package.json
└── docs/
    └── RAG.md               # This file
```

### Data Flow
```
Frontend (Next.js)
    ↓ HTTP requests
Backend (FastAPI)
    ↓
┌─────────────────────────────────────────────────┐
│                  API Layer                       │
│  jobs.py | resumes.py | candidates.py | etc.   │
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

## 5. Database Schema

### Tables

**jobs**
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| title | VARCHAR(255) | Job title |
| description | TEXT | Full job description |
| raw_description | TEXT | Original description |
| role | VARCHAR(100) | Extracted role (e.g., "Frontend Engineer") |
| required_skills | TEXT | JSON array of required skills |
| optional_skills | TEXT | JSON array of optional skills |
| experience_level | VARCHAR(50) | Required experience level |
| seniority | VARCHAR(50) | Seniority level (Junior/Mid/Senior) |
| domain | VARCHAR(100) | Industry domain |
| is_analyzed | BOOLEAN | Whether JD has been analyzed |
| created_at | TIMESTAMPTZ | Creation timestamp |
| updated_at | TIMESTAMPTZ | Last update timestamp |

**candidates**
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| job_id | INTEGER | Foreign key to jobs |
| name | VARCHAR(255) | Candidate name |
| email | VARCHAR(255) | Candidate email |
| phone | VARCHAR(50) | Phone number |
| raw_resume_text | TEXT | Raw text from resume |
| skills | TEXT | JSON array of skills |
| years_experience | INTEGER | Years of experience |
| experience_details | TEXT | JSON array of experience entries |
| education | TEXT | JSON array of education |
| certifications | TEXT | JSON array of certifications |
| is_parsed | BOOLEAN | Whether resume has been parsed |
| parsing_confidence | DOUBLE | Confidence score (0-1) |
| created_at | TIMESTAMPTZ | Creation timestamp |

**evaluations**
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| candidate_id | INTEGER | Foreign key to candidates |
| matched_skills | TEXT | JSON array of matched skills |
| missing_skills | TEXT | JSON array of missing skills |
| skills_match_percentage | DOUBLE | Match percentage (0-100) |
| experience_score | DOUBLE | Experience score (0-10) |
| experience_analysis | TEXT | Analysis of experience |
| risks | TEXT | JSON array of identified risks |
| risk_score | DOUBLE | Risk score (0-10) |
| strengths | TEXT | JSON array of strengths |
| weaknesses | TEXT | JSON array of weaknesses |
| reasoning | TEXT | Explanation of evaluation |
| recommendation | TEXT | Hiring recommendation |
| interview_focus | TEXT | JSON array of interview topics |
| suggested_questions | TEXT | JSON array of suggested questions |
| skills_score | DOUBLE | Skills match score |
| project_score | DOUBLE | Project quality score |
| domain_score | DOUBLE | Domain match score |
| transferable_score | DOUBLE | Transferable skills score |
| final_score | DOUBLE | Final weighted score (0-10) |
| is_complete | BOOLEAN | Whether evaluation is complete |
| evaluation_error | VARCHAR(500) | Error message if failed |
| created_at | TIMESTAMPTZ | Creation timestamp |

**rankings**
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| evaluation_id | INTEGER | Foreign key to evaluations |
| job_id | INTEGER | Foreign key to jobs |
| candidate_id | INTEGER | Foreign key to candidates |
| rank | INTEGER | Rank position (1 = best) |
| score | DOUBLE | Final score |
| percentile | DOUBLE | Percentile rank |
| summary | VARCHAR(1000) | Ranking summary |
| created_at | TIMESTAMPTZ | Creation timestamp |

**resumes**
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| candidate_id | INTEGER | Foreign key to candidates |
| filename | VARCHAR(255) | System filename |
| original_filename | VARCHAR(255) | Original upload filename |
| file_path | VARCHAR(500) | Full file path |
| file_size | INTEGER | File size in bytes |
| file_type | VARCHAR(50) | File extension (pdf/docx) |
| is_parsed | BOOLEAN | Whether file has been parsed |
| parse_error | VARCHAR(500) | Error message if failed |
| created_at | TIMESTAMPTZ | Creation timestamp |

---

## 6. API Endpoints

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

## 7. AI Agents

### Agent Architecture

Each agent is a specialized LLM prompt that handles a specific aspect of candidate evaluation.

| Agent | Input | Output | Purpose |
|-------|-------|--------|---------|
| **JobAnalysisAgent** | Job description | Role, skills, experience level | Understand job requirements |
| **ResumeParsingAgent** | Resume raw text | Name, email, skills, experience | Extract candidate info |
| **SkillsMatchAgent** | Candidate skills + Required skills | Match %, matched, missing | Match skills to requirements |
| **TransferableSkillsAgent** | Candidate skills + Missing skills | Transferable skills list | Find adjacent/transferable skills |
| **ExperienceEvaluationAgent** | Experience details + Required level | Score, strengths, concerns | Assess experience quality |
| **RiskAnalysisAgent** | Candidate profile | Risks, risk score, recommendation | Identify hiring risks |
| **JustificationAgent** | All evaluation data | Strengths, weaknesses, reasoning | Explain ranking decision |
| **InterviewGuidanceAgent** | Gaps + Risks | Interview questions, focus areas | Generate interview prep |

### Scoring Engine

The scoring engine combines multiple signals into a final score:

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

All scores normalized to 0-10 range.

---

## 8. Skill Mappings

Skills are mapped to related technologies and frameworks for better matching.

| Skill | Related Technologies |
|-------|---------------------|
| Python | django, flask, fastapi, pandas, numpy, scikit-learn, pytest, celery |
| JavaScript | nodejs, express, react, vue, angular, typescript, webpack, vite |
| Java | spring, hibernate, maven, gradle, junit, kotlin, scala |
| Go/Golang | gin, echo, fiber, gorilla, gorm, sqlx |
| PostgreSQL | postgres, psycopg2, sqlalchemy, supabase, neon |
| MongoDB | mongoose, mongoengine, atlas |
| Docker | containerization, docker-compose, kubernetes, k8s |
| AWS | ec2, s3, lambda, rds, dynamodb, sqs, sns |
| Git | github, gitlab, version control, ci/cd |
| React | nextjs, redux, hooks, react native |
| TypeScript | ts, tsx, zod, tRPC, prisma |
| SQL | postgresql, mysql, sqlite, query optimization |
| API | rest, graphql, grpc, openapi, swagger |
| DevOps | ci/cd, jenkins, github actions, docker, kubernetes |
| Testing | pytest, jest, mocha, cypress, selenium |

---

## 9. Transferable Skills

Transferable skills are related skills from which a candidate can easily adapt.

### Frontend to Backend
| From | To | Confidence | Rationale |
|------|-----|------------|-----------|
| React | React Native | High | Same framework, mobile context |
| JavaScript | TypeScript | High | Superset of JS, same ecosystem |
| HTML/CSS | Email Development | Medium | Markup and styling knowledge transfers |

### Backend to Frontend
| From | To | Confidence | Rationale |
|------|-----|------------|-----------|
| Node.js | React | High | Same JavaScript runtime |
| Python | Data Visualization | Medium | Pandas/Matplotlib concepts apply |

### Database Skills
| From | To | Confidence | Rationale |
|------|-----|------------|-----------|
| PostgreSQL | MySQL | High | Both relational SQL databases |
| MongoDB | DynamoDB | Medium | Both document databases |
| Redis | Memcached | Medium | Both in-memory key-value stores |

### Framework Adjacency
| From | To | Confidence | Rationale |
|------|-----|------------|-----------|
| Django | FastAPI | High | Both Python web frameworks |
| Express | FastAPI | Medium | API design patterns transfer |
| Spring Boot | Quarkus | High | Both Java frameworks |

---

## 10. Experience Level Indicators

### Junior (0-2 years)
**Characteristics:** Academic projects/internships, learning with guidance, limited production experience

**Green Flags:** Internships, bootcamp projects, open source contributions

**Red Flags:** Claims 5+ years with no notable projects

### Mid-Level (3-5 years)
**Characteristics:** Owns features end-to-end, mentors juniors, production experience

**Green Flags:** Led feature development, improved performance, mentored others

### Senior (6-10 years)
**Characteristics:** Technical leadership, system design, cross-team collaboration

**Green Flags:** Led technical projects, designed scalable systems, published content

### Staff+ (10+ years)
**Characteristics:** Organization-wide impact, strategic decisions, multi-team leadership

**Green Flags:** Technical vision docs, hiring improvements, industry recognition

---

## 11. Risk Indicators

### High Risk (Severity: High)
| Risk | Definition | Threshold | Questions |
|------|-----------|-----------|-----------|
| Short Tenure | <1 year at multiple companies | 3+ jobs in 5 years | Why leave quickly? What keeps you? |
| Frequent Field Changes | Constantly switching domains | 3+ pivots in 5 years | Walk through career progression |
| Employment Gaps | Unexplained gaps | >6 months | What did you do? How stayed current? |

### Medium Risk (Severity: Medium)
| Risk | Definition | Questions |
|------|-----------|-----------|
| Vague Descriptions | Generic job descriptions | What was biggest technical challenge? |
| Missing Dates | Employment without timelines | Clarify employment timeline |

---

## 12. Scoring Criteria

### Required Skills (35% weight)
| Match Type | Score |
|------------|-------|
| Exact match | 10 |
| Same technology family | 7 |
| Adjacent skill | 5 |
| Partial match | 3 |
| No match | 0 |

### Experience (25% weight)
| Level | Score |
|-------|-------|
| Excellent | 9 |
| Good | 7 |
| Adequate | 5 |
| Limited | 3 |
| Insufficient | 1 |

### Project Quality (15% weight)
| Type | Score |
|------|-------|
| Production scale | 10 |
| Production basic | 7 |
| Side projects impressive | 6 |
| Side projects basic | 4 |
| Academic only | 2 |

### Transferable Skills (10% weight)
| Transfer Level | Score |
|----------------|-------|
| Strong transfer | 10 |
| Moderate transfer | 7 |
| Weak transfer | 4 |
| No transfer | 0 |

### Domain Match (10% weight)
| Match Level | Score |
|-------------|-------|
| Same industry | 10 |
| Adjacent industry | 7 |
| Different but relevant | 5 |
| Different general | 3 |

---

## 13. Interview Focus Areas

### For Skill Gaps
**Questions:** How did you learn current skills? Tell about learning quickly? Resources for staying updated?

**Good Responses:** Shows self-directed learning, articulates process, concrete examples

### For Experience Gaps
**Questions:** Walk through a project you built? Most challenging bug? System design approach?

**Good Responses:** Explains technical decisions, understands trade-offs, shows problem-solving

### For Risk Signals
**Questions:** What are you looking for? What would make you stay? What learned from leaving?

**Good Responses:** Self-aware, clear about values, shows maturity

---

## 14. Justification Templates

### Strong Candidate
> "Strong alignment with role requirements. {skills_match}% skills match with {matched_count} exact and {transferable_count} transferable skills identified. {experience_years} years of relevant experience. Low risk profile."

### Good Candidate
> "Good fit with some areas of strength. Skills match at {skills_match}% with primary gaps in {missing_skills}. Experience is relevant. Consider for {next_steps}."

### Needs Assessment
> "Partial alignment with requirements. Key gaps include {gaps}. Strengths in {strengths}. Recommend focused interview on {interview_focus}."

### Not Recommended
> "Significant gaps in critical areas. Missing {critical_skills}. Experience below requirements. Consider for {alternative_roles} if available."

---

## 15. Role-Specific Criteria

### Frontend Engineer
| Category | Requirements |
|----------|--------------|
| Must Have | HTML, CSS, JavaScript, React/Vue/Angular |
| Good to Have | TypeScript, Testing, Performance, Accessibility |
| Senior Expectations | System design, Code architecture, Mentoring |

### Backend Engineer
| Category | Requirements |
|----------|--------------|
| Must Have | Server-side language, Databases, API design, Git |
| Good to Have | Caching, Message queues, Authentication, Testing |
| Senior Expectations | Distributed systems, DB optimization, Security |

### Full-Stack Engineer
| Category | Requirements |
|----------|--------------|
| Must Have | Frontend, Backend, Databases, Git |
| Good to Have | DevOps, CI/CD, Cloud, Testing |
| Senior Expectations | Architecture, Technical leadership |

### DevOps Engineer
| Category | Requirements |
|----------|--------------|
| Must Have | Docker, CI/CD, Cloud platform, Linux |
| Good to Have | Kubernetes, Terraform, Monitoring |
| Senior Expectations | Platform architecture, Incident response |

### Data Engineer
| Category | Requirements |
|----------|--------------|
| Must Have | SQL, Python/Scala, ETL, Data warehousing |
| Good to Have | Spark, Airflow, Kafka |
| Senior Expectations | Data modeling, Pipeline architecture |

### ML Engineer
| Category | Requirements |
|----------|--------------|
| Must Have | Python, ML frameworks, SQL, Statistics |
| Good to Have | Deep learning, MLOps, Cloud ML |
| Senior Expectations | Model deployment, Feature engineering, A/B testing |

---

*Version 2.0.0 | Last Updated: 2026-05-09*
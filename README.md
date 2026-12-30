
# BriefReady 🚀
### Turn Unclear Project Requests into Clear, Actionable Briefs

BriefReady is an AI-powered requirement intelligence platform that helps freelancers and clients transform vague project requests into structured, evidence-backed project briefs.

**Built by Just-Coders for HackTheFuture Round 2.**

---

## 💡 The Problem

Clients often describe projects using incomplete or vague requirements, leading to misunderstandings, scope changes and unnecessary rework.

## ✨ Our Solution

BriefReady analyses project requests, identifies missing information and guides clients and freelancers towards a shared understanding of project scope.

## 🔑 Key Features

- **AI Requirement Analysis:** Classifies requirements as Confirmed, Unclear or Missing, with source evidence.
- **Project Workspace:** Create, manage and track projects.
- **Freelancer Dashboard:** Review AI findings, edit requirements and monitor coverage.
- **Guided Client Discovery:** Share questions through private client sessions and collect responses.
- **Visual Discovery:** Explore design references, select preferences, combine elements or reject suggestions.
- **Scope Management:** Propose requirement updates with separate client confirmation and freelancer review.
- **Structured Briefs:** Organise agreed scope, deliverables and unresolved decisions.
- **Domain-Specific Workflows:** Support Web, Mobile and Branding projects.

## 🛠️ Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI, Pydantic |
| Database & Storage | Supabase |
| AI Providers | Google Gemini, Groq, OpenRouter |
| Version Control | Git, GitHub |

## 🏗️ Architecture

```text
Frontend (React + TypeScript)
             |
             v
       FastAPI Backend
             |
     +-------+--------+
     |       |        |
     AI   Discovery  Brief
  Services  Services Generation
             |
             v
     Supabase Database
       & File Storage
```

## ▶️ Run Locally

**1. Clone the repository**

```bash
git clone https://github.com/j-a-tin-arora/Just-Coders_BriefReady.git
cd Just-Coders_BriefReady
```

**2. Start the backend**

```powershell
cd Backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Configure the required Supabase and AI provider credentials in `Backend/.env` before starting.

**3. Start the frontend**

In a separate terminal:

```bash
cd Frontend
npm install
npm run dev
```

## 👥 Team – Just-Coders

- **Bhumi:** Backend, AI integration, database and APIs.
- **Jatin:** Frontend, UI/UX and frontend integration.

## 🚀 Planned Round 3 Improvements

1. Collaborative version history.
2. Multilingual support.
3. Voice and image multimodal input.

---

**Repository:** [Just-Coders_BriefReady](https://github.com/j-a-tin-arora/Just-Coders_BriefReady)

**Project:** BriefReady | HackTheFuture Round 2

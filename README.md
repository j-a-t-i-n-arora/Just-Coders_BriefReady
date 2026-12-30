
# BriefReady

### From Unclear Project Requests to Clear, Actionable Requirements

BriefReady is an AI-assisted requirement intelligence and guided discovery platform that helps freelancers, small teams, and clients turn incomplete project requests into structured, understandable, and actionable project briefs.

Instead of making assumptions about what a client wants, BriefReady identifies confirmed requirements, unclear information, and missing decisions. It helps project creators and clients clarify expectations before development or design work begins.

**Team:** Just-Coders  
**Project:** HackTheFuture – Round 2

---

## 1. Problem Statement

Project requests often arrive through informal messages, emails, or conversations. They may not clearly specify:

- Required pages, screens, or features.
- Design preferences and visual direction.
- Technical requirements and constraints.
- Content and asset responsibilities.
- Deadlines and deliverables.
- Acceptance criteria and definition of completion.

These gaps can lead to misunderstandings, rework, delays, and disagreements between clients and project creators.

BriefReady addresses this problem by converting unstructured requests into evidence-backed requirements and guiding both sides through the clarification process.

---

## 2. Key Features

### Requirement Analysis

- Analyse the original project request using AI.
- Classify requirements as **Confirmed, Unclear, or Missing**.
- Preserve the original request.
- Identify vague wording, contradictions, and potential conflicts.
- Display source evidence for confirmed and unclear requirements.
- Calculate requirement coverage.

### Project Workspace

- Create and manage projects.
- View project details and update project information.
- Manage project status.
- Keep project analysis and discovery information organised.

### Freelancer Review & Dashboard

- Review AI-generated requirements.
- Edit requirement interpretations and explanations.
- Track reviewed and pending requirements.
- Monitor requirement coverage and project-level review progress.

### Guided Client Discovery

- Create private client discovery sessions.
- Share selected questions with clients.
- Collect plain-language answers.
- Record client responses and visual preferences.
- Allow freelancers to review client answers.
- Support brief review and approval workflows.

### Visual Discovery & Preferences

- Present curated visual design references.
- Allow clients to like, dislike, or partially accept visual examples.
- Capture preferred and rejected design elements.
- Support combining visual preferences and written instructions.
- Allow clients to reject all presented options.

### Requirement Updates & Scope Management

- Prepare proposed requirement updates from discovery responses.
- Keep client confirmation separate from AI suggestions.
- Support client confirmation or correction.
- Allow project creators to review proposed changes.
- Preserve the original requirement context.

### Domain-Specific Workflows

BriefReady is designed to support three project domains:

- **Web:** Pages, navigation, responsive behaviour, forms, CMS, and integrations.
- **Mobile:** Platforms, screens, navigation, permissions, and mobile-specific functionality.
- **Branding:** Brand identity, logo, colours, typography, and visual applications.

### Brief Generation & Export

- Generate structured project briefs.
- Organise agreed scope, deliverables, and unresolved decisions.
- Support brief review and approval.
- Provide document export functionality where enabled.

### Visual Concept Generation

The project includes an advanced visual concept generation workflow intended to help clients explore possible design directions. Generated concepts should be treated as illustrative references, not final approved designs.

---

## 3. Project Architecture

The repository is organised into two main applications:

```text
Just-Coders_BriefReady/
│
├── Frontend/
│   ├── React application
│   ├── TypeScript
│   └── Vite
│
├── Backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── schemas/
│   │   └── services/
│   ├── preset_assets/
│   ├── .env
│   └── requirements.txt
│
├── .gitignore
└── README.md
```

### High-Level Data Flow

```text
Project Creator
      |
      v
Frontend Application
      |
      v
FastAPI Backend
      |
      +------ AI Analysis Services
      |
      +------ Requirement & Question Services
      |
      +------ Discovery & Review Services
      |
      +------ Brief Generation Services
      |
      v
Supabase Database & Storage
      |
      v
Structured Project Brief
```

---

## 4. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Data Validation | Pydantic |
| Database | Supabase PostgreSQL |
| File Storage | Supabase Storage |
| AI Providers | Google Gemini, Groq, OpenRouter |
| API Documentation | FastAPI Swagger / OpenAPI |
| Version Control | Git and GitHub |

AI providers and models are configured through environment variables and backend service configuration.

---

## 5. Backend Setup

### Prerequisites

- Python 3.13 or compatible version.
- Git.
- Supabase project and credentials.
- Required AI provider credentials.

### Installation

Clone the repository:

```bash
git clone https://github.com/j-a-tin-arora/Just-Coders_BriefReady.git
cd Just-Coders_BriefReady
```

Navigate to the backend:

```bash
cd Backend
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the environment variables in a local `.env` file. Never commit credentials or secret keys.

Start the backend:

```bash
python -m uvicorn app.main:app --reload
```

Backend API:

`http://127.0.0.1:8000`

Swagger documentation:

`http://127.0.0.1:8000/docs`

---

## 6. Frontend Setup

Navigate to the frontend folder:

```bash
cd Frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the local URL displayed in the terminal.

Configure the frontend API base URL using the project's environment configuration.

---

## 7. Database & Storage

BriefReady uses Supabase for persistent project data and visual assets.

The backend uses database tables for:

- Projects.
- Requirement analysis.
- Question bank.
- Project questions.
- Client answers.
- Requirement reviews.
- Client sessions.
- Generated briefs.
- Design samples.
- Requirement update proposals.

Supabase Storage is used for visual design samples and generated design previews.

Database migrations and environment configuration must be applied before running the complete application.

---

## 8. Responsible AI & Security

BriefReady follows these principles:

- AI suggestions must not silently become confirmed requirements.
- Original client requests should remain preserved.
- Confirmed and unclear requirements should have traceable source evidence.
- Clients must explicitly confirm their preferences.
- Private discovery sessions must use access-controlled links.
- API keys and service credentials must remain outside the source repository.
- Visual concepts must be distinguished from final approved designs.
- Human review remains part of requirement and scope decisions.

---

## 9. Team Contributions

**Team: Just-Coders**

- **Bhumi:** Backend development, AI integration, database design, API development, requirement analysis, and backend workflows.
- **Jatin:** Frontend development, user interface, user experience, and frontend integration.

Both team members contribute to product planning, testing, and overall project integration.

---

## 10. Round 3 Planned Improvements

The following improvements are planned for the next development round:

1. **Collaborative Version History:** Track requirement changes and support multiple collaborators.
2. **Multilingual Support:** Make discovery and requirement clarification accessible in multiple languages.
3. **Voice and Image Multimodal Input:** Allow users to communicate project requirements using voice and images.

---

## 11. Project Status

BriefReady is being developed as a functional product for HackTheFuture Round 2.

Implementation, integration testing, and deployment verification are ongoing. Feature availability should be evaluated against the latest tested build.

---

## Repository

[Just-Coders_BriefReady – GitHub](https://github.com/j-a-tin-arora/Just-Coders_BriefReady)

**Team:** Just-Coders  
**Project:** BriefReady – HackTheFuture Round 2

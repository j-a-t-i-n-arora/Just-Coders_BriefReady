
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException


from app.schemas.project import ProjectCreate
from app.schemas.answers import ClientAnswerCreate

from app.services.analysis_service import analyse_requirements
from app.services.question_bank_service import fetch_question_bank
from app.services.question_matching_service import match_questions
from app.services.client_answer_service import submit_client_answer

from app.database import supabase


# ==================================================
# 1. FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="BriefReady API",
    description="Backend API for the BriefReady project briefing platform.",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================================================
# 2. HOME ENDPOINT
# ==================================================

@app.get("/")
def home():
    return {
        "message": "Welcome to BriefReady API!",
        "status": "running"
    }


# ==================================================
# 3. HEALTH CHECK
# ==================================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "BriefReady"
    }


# ==================================================
# 4. CREATE AND SAVE PROJECT
# ==================================================

@app.post("/projects")
def create_project(project: ProjectCreate):
    try:
        project_data = {
            "project_name": project.project_name,
            "original_request": project.original_request,
            "additional_context": project.additional_context,
            "domain": project.domain
        }

        response = (
            supabase.table("projects")
            .insert(project_data)
            .execute()
        )

        return {
            "message": "Project saved successfully!",
            "project": response.data[0]
        }

    except Exception as error:
        print("Project creation failed:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Could not save project. Please try again."
        )


# ==================================================
# 5. ANALYSE PROJECT REQUIREMENTS
# ==================================================

@app.post("/projects/analyse")
def analyse_project(project: ProjectCreate):
    try:
        analysis = analyse_requirements(
            project_name=project.project_name,
            original_request=project.original_request,
            additional_context=project.additional_context,
            domain=project.domain
        )

        return analysis

    except Exception as error:
        print("Project analysis failed:", str(error))

        raise HTTPException(
            status_code=502,
            detail="Requirement analysis failed. Please try again."
        )


# ==================================================
# 6. ANALYSE AND MATCH PROJECT QUESTIONS
# ==================================================

@app.post("/projects/{project_id}/analyse-and-match")
def analyse_and_match_project(project_id: str):
    try:
        # Fetch existing project.
        project_response = (
            supabase.table("projects")
            .select("*")
            .eq("id", project_id)
            .limit(1)
            .execute()
        )

        if not project_response.data:
            raise HTTPException(
                status_code=404,
                detail="Project not found."
            )

        project = project_response.data[0]

        # Check whether analysis already exists.
        saved_analysis_response = (
            supabase.table("requirement_analysis")
            .select("analysis_data")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )

        if saved_analysis_response.data:
            analysis_data = saved_analysis_response.data[0][
                "analysis_data"
            ]
            analysis_reused = True

        else:
            # Run AI analysis only when no saved analysis exists.
            analysis = analyse_requirements(
                project_name=project["project_name"],
                original_request=project["original_request"],
                additional_context=project.get("additional_context"),
                domain=project["domain"]
            )

            if hasattr(analysis, "model_dump"):
                analysis_data = analysis.model_dump(mode="json")
            elif hasattr(analysis, "dict"):
                analysis_data = analysis.dict()
            else:
                analysis_data = analysis

            # Save analysis in Supabase.
            supabase.table("requirement_analysis").insert({
                "project_id": project_id,
                "analysis_data": analysis_data
            }).execute()

            analysis_reused = False

        # Fetch and match domain-specific questions.
        if project["domain"] in {"Web", "Mobile", "Branding"}:
            question_bank = fetch_question_bank(project["domain"])

            matched_questions = match_questions(
                analysis=analysis_data,
                domain=project["domain"],
                question_bank=question_bank
            )
        else:
            matched_questions = []

        # Save matched questions without creating duplicates.
        if matched_questions:
            project_question_rows = [
                {
                    "project_id": project_id,
                    "question_id": question["question_id"],
                    "priority": question["priority"],
                    "status": "Pending"
                }
                for question in matched_questions
            ]

            supabase.table("project_questions").upsert(
                project_question_rows,
                on_conflict="project_id,question_id",
                ignore_duplicates=True
            ).execute()

        return {
            "message": "Project analysis and question matching completed.",
            "project_id": project_id,
            "analysis_reused": analysis_reused,
            "analysis": analysis_data,
            "matched_questions": matched_questions,
            "total_matched_questions": len(matched_questions)
        }

    except HTTPException:
        raise

    except Exception as error:
        print("Analysis and matching failed:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Could not complete project analysis and matching."
        )


# ==================================================
# 7. CLIENT ANSWER AND FOLLOW-UP API
# ==================================================

@app.post("/project-questions/{project_question_id}/answer")
def submit_answer(
    project_question_id: str,
    answer_data: ClientAnswerCreate
):
    try:
        result = submit_client_answer(
            project_question_id=project_question_id,
            answer=answer_data.answer
        )

        return {
            "message": "Client answer saved successfully.",
            **result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception as error:
        print("Client answer submission failed:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Could not save client answer. Please try again."
        )

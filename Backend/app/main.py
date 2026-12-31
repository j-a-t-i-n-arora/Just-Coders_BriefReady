
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from io import BytesIO
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from pydantic import BaseModel, Field, model_validator
from typing import Literal

from app.database import supabase

from app.schemas.project import ProjectCreate
from app.schemas.answers import ClientAnswerCreate
from app.schemas.analysis import RequirementAnalysis, RequirementReviewCreate
from app.schemas.requirement_updates import (
    RequirementUpdateProposalCreate,
    ClientRequirementConfirmation,
    RequirementUpdateReview,
)

from app.services.analysis_service import (
    analyse_requirements,
    detect_project_domain,
)
from app.services.requirement_update_service import (
    generate_requirement_update_proposal,
    get_requirement_update_proposals,
    confirm_requirement_update,
    review_requirement_update_proposal,
)
from app.services.question_bank_service import fetch_question_bank

from app.services.question_matching_service import (
    generate_complete_question_list,
)
from app.services.requirement_review_service import (
    save_requirement_review,
    get_project_requirement_reviews,
    save_creator_edited_analysis,
)
from app.services.client_answer_service import (
    submit_client_answer,
    get_client_answers_for_project,
)
from app.services.client_answer_review_service import (
    save_client_answer_review,
    get_client_answer_reviews,
)
from app.services.client_approval_service import (
    get_pending_client_brief,
    update_client_brief_approval,
)
from app.services.brief_generation_service import (
    generate_and_save_project_brief,
    get_latest_saved_brief,
    render_brief_pdf,
    render_brief_docx,
)
from app.services.session_service import (
    create_client_session,
    validate_client_session,
    revoke_client_session,
)

from app.services.project_question_service import (
    get_project_questions,
    update_question_selection,
    save_ai_questions,
)

from app.services.image_generation_service import generate_design_preview


# ==================================================
# 1. REQUEST SCHEMAS AND CONSTANTS
# ==================================================

ALLOWED_PROJECT_STATUSES = {
    "created",
    "in_progress",
    "completed",
    "cancelled",
}


class DesignPreviewRequest(BaseModel):
    project_description: str = Field(
        ...,
        min_length=10,
        max_length=5000,
    )

    design_preferences: str = Field(
        ...,
        min_length=3,
        max_length=3000,
    )

    domain: str


class ProjectUpdate(BaseModel):
    project_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    original_request: str | None = Field(
        default=None,
        min_length=10,
    )

    additional_context: str | None = None

    domain: str | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided."
            )

        if self.domain is not None:
            if self.domain not in {
                "Web",
                "Mobile",
                "Branding",
                "Other",
            }:
                raise ValueError(
                    "Unsupported project domain."
                )

        return self


class ClientSessionCreate(BaseModel):
    lifetime_days: int = Field(default=7, ge=1, le=30)


class ClientAnswerReviewCreate(BaseModel):
    review_status: Literal["Pending", "Reviewed", "Needs clarification"] = "Reviewed"
    reviewer_note: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def clean_reviewer_note(self):
        if self.reviewer_note is not None:
            self.reviewer_note = self.reviewer_note.strip() or None
        return self


class ClientBriefApprovalCreate(BaseModel):
    approval_status: Literal["Approved", "Rejected"]


# ==================================================
# 2. FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="BriefReady API",
    description="AI-assisted project briefing and discovery platform",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://just-coders-brief-ready.vercel.app",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Swagger security scheme for private client discovery sessions.
client_session_bearer = HTTPBearer(auto_error=False)


# ==================================================
# 3. HOME
# ==================================================

@app.get("/")
def home():
    return {
        "message": "Welcome to BriefReady API!",
        "status": "running",
    }


# ==================================================
# 4. HEALTH CHECK
# ==================================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "BriefReady",
    }


# ==================================================
# 5. CREATE PROJECT
# ==================================================

@app.post("/projects")
def create_project(project: ProjectCreate):
    try:
        final_domain = project.domain

        # Automatically detect domain when frontend sends Other
        if final_domain == "Other":
            final_domain = detect_project_domain(
                project_name=project.project_name,
                original_request=project.original_request,
                additional_context=project.additional_context,
            )

        project_data = {
            "project_name": project.project_name,
            "original_request": project.original_request,
            "additional_context": project.additional_context,
            "domain": final_domain,
        }

        response = (
            supabase.table("projects")
            .insert(project_data)
            .execute()
        )

        if not response.data:
            raise ValueError("Project was not saved.")

        return {
            "message": "Project saved successfully!",
            "project": response.data[0],
        }

    except Exception as error:
        print("Project creation failed:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Could not save project.",
        )


# ==================================================
# 6. ANALYSE PROJECT REQUIREMENTS
# ==================================================

@app.post("/projects/analyse")
def analyse_project(project: ProjectCreate):
    try:
        analysis = analyse_requirements(
            project_name=project.project_name,
            original_request=project.original_request,
            additional_context=project.additional_context,
            domain=project.domain,
        )

        if hasattr(analysis, "model_dump"):
            return analysis.model_dump(mode="json")

        return analysis.dict()

    except Exception as error:
        print("Project analysis failed:", str(error))

        raise HTTPException(
            status_code=502,
            detail="Requirement analysis failed.",
        )


# ==================================================
# 7. ANALYSE AND GENERATE COMPLETE QUESTION LIST
# ==================================================

@app.post("/projects/{project_id}/analyse-and-match")
def analyse_and_match_project(project_id: str):

    try:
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
                detail="Project not found.",
            )

        project = project_response.data[0]

        saved_analysis_response = (
            supabase.table("requirement_analysis")
            .select("analysis_data")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )

        if saved_analysis_response.data:
            analysis_data = (
                saved_analysis_response.data[0]["analysis_data"]
            )
            analysis_reused = True

        else:
            analysis = analyse_requirements(
                project_name=project["project_name"],
                original_request=project["original_request"],
                additional_context=project.get("additional_context"),
                domain=project["domain"],
            )

            if hasattr(analysis, "model_dump"):
                analysis_data = analysis.model_dump(mode="json")
            else:
                analysis_data = analysis.dict()

            supabase.table("requirement_analysis").insert({
                "project_id": project_id,
                "analysis_data": analysis_data,
            }).execute()

            analysis_reused = False

        supported_domains = {
            "Web",
            "Mobile",
            "Branding",
        }

        if project["domain"] not in supported_domains:
            return {
                "message": (
                    "Analysis completed. Question generation "
                    "is not available for this domain yet."
                ),
                "project_id": project_id,
                "analysis_reused": analysis_reused,
                "analysis": analysis_data,
                "matched_questions": [],
                "ai_generated_questions": [],
                "questions": [],
                "total_matched_questions": 0,
                "total_ai_generated_questions": 0,
                "total_questions": 0,
            }

        question_bank = fetch_question_bank(
            project["domain"]
        )

        complete_result = generate_complete_question_list(
            project_name=project["project_name"],
            original_request=project["original_request"],
            additional_context=project.get("additional_context"),
            domain=project["domain"],
            analysis=analysis_data,
            question_bank=question_bank,
        )

        all_generated_questions = complete_result.get(
            "questions", []
        )

        matched_questions = [
            question
            for question in all_generated_questions
            if question.get("source", "question_bank")
            == "question_bank"
        ]

        ai_generated_questions = [
            question
            for question in all_generated_questions
            if question.get("source") == "ai_generated"
        ]

        if matched_questions:
            project_question_rows = []

            for question in matched_questions:
                question_id = question.get("question_id")

                if not question_id:
                    continue

                project_question_rows.append({
                    "project_id": project_id,
                    "question_id": question_id,
                    "priority": question.get(
                        "priority", "Medium"
                    ),
                    "status": "Pending",
                    "source": "question_bank",
                })

            if project_question_rows:
                supabase.table("project_questions").upsert(
                    project_question_rows,
                    on_conflict="project_id,question_id",
                    ignore_duplicates=True,
                ).execute()

        saved_ai_questions = save_ai_questions(
            project_id=project_id,
            ai_questions=ai_generated_questions,
        )

        final_questions = get_project_questions(
            project_id
        )

        priority_order = {
            "High": 1,
            "Medium": 2,
            "Low": 3,
        }

        final_questions.sort(
            key=lambda question: priority_order.get(
                question.get("priority", "Low"),
                4,
            )
        )

        priority_groups = {
            "High": [],
            "Medium": [],
            "Low": [],
        }

        for question in final_questions:
            priority = question.get("priority", "Medium")

            if priority not in priority_groups:
                priority = "Medium"

            priority_groups[priority].append(question)

        return {
            "message": (
                "Analysis and complete question generation "
                "completed successfully."
            ),
            "project_id": project_id,
            "analysis_reused": analysis_reused,
            "analysis": analysis_data,
            "matched_questions": matched_questions,
            "ai_generated_questions": ai_generated_questions,
            "questions": final_questions,
            "priority_groups": priority_groups,
            "total_matched_questions": len(matched_questions),
            "total_ai_generated_questions": len(
                ai_generated_questions
            ),
            "total_questions": len(final_questions),
            "saved_ai_questions": len(saved_ai_questions),
        }

    except HTTPException:
        raise

    except Exception as error:
        print(
            "Analysis and question generation failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not complete analysis and question generation.",
        )


# ==================================================
# 8. FETCH PROJECT QUESTIONS
# ==================================================

@app.get("/projects/{project_id}/questions")
def fetch_project_questions(project_id: str):

    try:
        questions = get_project_questions(project_id)

        return {
            "project_id": project_id,
            "questions": questions,
            "total": len(questions),
        }

    except Exception as error:
        print(
            "Fetching project questions failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not fetch project questions.",
        )


# ==================================================
# 9. SELECT OR UNSELECT QUESTION
# ==================================================

@app.patch(
    "/project-questions/{project_question_id}/selection"
)
def select_project_question(
    project_question_id: str,
    is_selected: bool,
):

    try:
        updated_question = update_question_selection(
            project_question_id=project_question_id,
            is_selected=is_selected,
        )

        return {
            "message": "Question selection updated successfully.",
            "question": updated_question,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except Exception as error:
        print(
            "Question selection failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not update question selection.",
        )


# ==================================================
# 10. FETCH SELECTED QUESTIONS FOR CLIENT DISCOVERY
# ==================================================

@app.get("/projects/{project_id}/discovery-questions")
def fetch_client_discovery_questions(project_id: str):
    """
    Return only questions explicitly selected by the freelancer.
    """

    try:
        project_response = (
            supabase.table("projects")
            .select("id")
            .eq("id", project_id)
            .limit(1)
            .execute()
        )

        if not project_response.data:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        all_questions = get_project_questions(project_id)

        selected_questions = [
            question
            for question in all_questions
            if question.get("is_selected") is True
        ]

        return {
            "message": (
                "Selected discovery questions fetched successfully."
            ),
            "project_id": project_id,
            "questions": selected_questions,
            "total": len(selected_questions),
        }

    except HTTPException:
        raise

    except Exception as error:
        print(
            "Fetching client discovery questions failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not fetch selected discovery questions.",
        )


# ==================================================
# 11. SUBMIT CLIENT ANSWER
# ==================================================

@app.post(
    "/project-questions/{project_question_id}/answer"
)
def submit_answer(
    project_question_id: str,
    answer_data: ClientAnswerCreate,
    credentials: HTTPAuthorizationCredentials | None = Depends(
        client_session_bearer
    ),
):
    """Save a client answer only when the bearer session owns the question's project."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A Bearer session token is required.",
        )

    try:
        session = validate_client_session(credentials.credentials.strip())
        session_project_id = session["project_id"]

        project_question_response = (
            supabase.table("project_questions")
            .select("id, project_id, is_selected")
            .eq("id", project_question_id)
            .limit(1)
            .execute()
        )

        if not project_question_response.data:
            raise HTTPException(
                status_code=404,
                detail="Project question not found.",
            )

        project_question = project_question_response.data[0]
        if project_question.get("project_id") != session_project_id:
            raise HTTPException(
                status_code=403,
                detail="This session cannot access the requested project question.",
            )

        if project_question.get("is_selected") is not True:
            raise HTTPException(
                status_code=403,
                detail="This question was not selected for client discovery.",
            )

        result = submit_client_answer(
            project_question_id=project_question_id,
            answer=answer_data.model_dump(mode="json"),
        )

        return {
            "message": "Client answer saved successfully.",
            "project_id": session_project_id,
            **result,
        }

    except HTTPException:
        raise
    except ValueError as error:
        raise HTTPException(
            status_code=401,
            detail=str(error),
        )
    except Exception as error:
        print(
            "Client answer submission failed:",
            str(error),
        )
        raise HTTPException(
            status_code=500,
            detail="Could not save client answer.",
        )


# ==================================================
# 12. GENERATE TEXT-BASED DESIGN PREVIEW
# ==================================================

@app.post("/projects/{project_id}/design-preview")
def create_design_preview(
    project_id: str,
    request: DesignPreviewRequest,
):

    try:
        project_response = (
            supabase.table("projects")
            .select("id, domain")
            .eq("id", project_id)
            .limit(1)
            .execute()
        )

        if not project_response.data:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        project = project_response.data[0]

        if request.domain != project["domain"]:
            raise HTTPException(
                status_code=400,
                detail="Project domain does not match.",
            )

        if request.domain not in {
            "Web",
            "Mobile",
            "Branding",
        }:
            raise HTTPException(
                status_code=400,
                detail="Unsupported project domain.",
            )

        result = generate_design_preview(
            project_description=request.project_description,
            design_preferences=request.design_preferences,
            domain=request.domain,
            project_id=project_id,
        )

        return result

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        print(
            "Design preview generation failed:",
            str(error),
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Design preview generation failed. Please try again."
            ),
        )


# ==================================================
# 13. FETCH DESIGN SAMPLES / PRESETS
# ==================================================

@app.get("/design-samples")
def fetch_design_samples(
    domain: str = Query(
        ...,
        description="Supported values: Web, Mobile, Branding",
    ),
    project_category: str | None = Query(
        default=None,
        description="Exact project category stored in design_samples",
    ),
    visual_style: str | None = Query(
        default=None,
        description="Exact visual style stored in the tagline column",
    ),
):
    """
    Fetch active visual presets for the requested domain.
    Optional category and visual-style filters use exact stored values.
    """

    try:
        supported_domains = {
            "Web",
            "Mobile",
            "Branding",
        }

        if domain not in supported_domains:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Unsupported domain. Use Web, Mobile, or Branding."
                ),
            )

        query = (
            supabase.table("design_samples")
            .select(
                "id, project_category, domain, name, tagline, "
                "description, preview_url, design_data, "
                "display_order"
            )
            .eq("domain", domain)
            .eq("is_active", True)
        )

        if project_category and project_category.strip():
            query = query.eq(
                "project_category",
                project_category.strip(),
            )

        if visual_style and visual_style.strip():
            query = query.eq(
                "tagline",
                visual_style.strip(),
            )

        response = (
            query
            .order("display_order")
            .execute()
        )

        samples = response.data or []

        return {
            "message": "Design samples fetched successfully.",
            "domain": domain,
            "project_category": project_category,
            "visual_style": visual_style,
            "design_samples": samples,
            "total": len(samples),
        }

    except HTTPException:
        raise

    except Exception as error:
        print(
            "Fetching design samples failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not fetch design samples.",
        )


@app.get("/design-samples/filters")
def fetch_design_sample_filters(
    domain: str = Query(
        ...,
        description="Supported values: Web, Mobile, Branding",
    ),
):
    """
    Return distinct categories and visual styles available for a domain.
    This lets the frontend build filters without hardcoding preset names.
    """

    try:
        supported_domains = {
            "Web",
            "Mobile",
            "Branding",
        }

        if domain not in supported_domains:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Unsupported domain. Use Web, Mobile, or Branding."
                ),
            )

        response = (
            supabase.table("design_samples")
            .select("project_category, tagline")
            .eq("domain", domain)
            .eq("is_active", True)
            .execute()
        )

        rows = response.data or []

        categories = sorted({
            row["project_category"].strip()
            for row in rows
            if row.get("project_category")
            and row["project_category"].strip()
        }, key=str.casefold)

        visual_styles = sorted({
            row["tagline"].strip()
            for row in rows
            if row.get("tagline")
            and row["tagline"].strip()
        }, key=str.casefold)

        return {
            "message": "Design sample filters fetched successfully.",
            "domain": domain,
            "categories": categories,
            "visual_styles": visual_styles,
            "total_categories": len(categories),
            "total_visual_styles": len(visual_styles),
        }

    except HTTPException:
        raise

    except Exception as error:
        print(
            "Fetching design sample filters failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not fetch design sample filters.",
        )


# ==================================================
# 14. FETCH ALL PROJECTS
# ==================================================

@app.get("/projects")
def fetch_all_projects():
    """
    Fetch all projects, with the newest projects first.
    """

    try:
        response = (
            supabase.table("projects")
            .select(
                "id, project_name, domain, status, created_at, updated_at"
            )
            .order("created_at", desc=True)
            .execute()
        )

        projects = response.data or []

        return {
            "message": "Projects fetched successfully.",
            "total": len(projects),
            "projects": projects,
        }

    except Exception as error:
        print("Fetching projects failed:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Could not fetch projects.",
        )


# ==================================================
# 15. FETCH SINGLE PROJECT DETAILS
# ==================================================

@app.get("/projects/{project_id}")
def fetch_single_project(project_id: str):
    """
    Fetch complete details of one project using its ID.
    """

    try:
        response = (
            supabase.table("projects")
            .select("*")
            .eq("id", project_id)
            .limit(1)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        return {
            "message": "Project fetched successfully.",
            "project": response.data[0],
        }

    except HTTPException:
        raise

    except Exception as error:
        print(
            "Fetching single project failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not fetch project details.",
        )


# ==================================================
# 16. UPDATE PROJECT DETAILS
# ==================================================

@app.patch("/projects/{project_id}")
def update_project(
    project_id: str,
    project_data: ProjectUpdate,
):

    try:
        update_data = project_data.model_dump(
            exclude_unset=True
        )

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="At least one field must be provided.",
            )

        existing_project = (
            supabase.table("projects")
            .select("id")
            .eq("id", project_id)
            .limit(1)
            .execute()
        )

        if not existing_project.data:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        response = (
            supabase.table("projects")
            .update(update_data)
            .eq("id", project_id)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=500,
                detail="Project could not be updated.",
            )

        return {
            "message": "Project updated successfully.",
            "project": response.data[0],
        }

    except HTTPException:
        raise

    except Exception as error:
        print("Project update failed:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Could not update project.",
        )


# ==================================================
# 17. PROJECT STATUS MANAGEMENT
# ==================================================

@app.patch("/projects/{project_id}/status")
def update_project_status(
    project_id: str,
    status: str = Query(
        ...,
        description=(
            "Allowed values: created, in_progress, "
            "completed, cancelled"
        ),
    ),
):

    try:
        if status not in ALLOWED_PROJECT_STATUSES:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid project status. Allowed values: "
                    "created, in_progress, completed, cancelled."
                ),
            )

        existing_project = (
            supabase.table("projects")
            .select("id")
            .eq("id", project_id)
            .limit(1)
            .execute()
        )

        if not existing_project.data:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        response = (
            supabase.table("projects")
            .update({"status": status})
            .eq("id", project_id)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=500,
                detail="Project status could not be updated.",
            )

        return {
            "message": "Project status updated successfully.",
            "project_id": project_id,
            "status": response.data[0]["status"],
        }

    except HTTPException:
        raise

    except Exception as error:
        print(
            "Project status update failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not update project status.",
        )


# ==================================================
# 18. SAVE FREELANCER REQUIREMENT REVIEW
# ==================================================

@app.put("/projects/{project_id}/requirement-reviews")
def create_or_update_requirement_review(
    project_id: str,
    review_data: RequirementReviewCreate,
):
    """
    Save or update a freelancer's review of an AI-generated
    requirement.

    Original AI status and priority remain unchanged.
    Freelancer decisions are stored separately.
    """

    try:
        result = save_requirement_review(
            project_id=project_id,
            review_data=review_data,
        )

        return {
            "message": "Requirement review saved successfully.",
            "project_id": project_id,
            "review": result,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        print(
            "Saving requirement review failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not save requirement review.",
        )
# ==================================================
# 19. FETCH FREELANCER REQUIREMENT REVIEWS
# ==================================================

@app.get("/projects/{project_id}/requirement-reviews")
def fetch_requirement_reviews(project_id: str):
    """
    Fetch AI requirements together with freelancer review decisions.
    """

    try:
        result = get_project_requirement_reviews(
            project_id=project_id
        )

        return {
            "message": "Requirement reviews fetched successfully.",
            **result,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except Exception as error:
        print(
            "Fetching requirement reviews failed:",
            str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Could not fetch requirement reviews.",
        )

# ==================================================
# 20. SAVE CREATOR-EDITED REQUIREMENT ANALYSIS
# ==================================================

@app.patch("/projects/{project_id}/analysis")
def update_creator_edited_analysis(
    project_id: str,
    analysis_data: RequirementAnalysis,
):
    """Save creator edits separately without changing original client evidence."""
    try:
        saved_analysis = save_creator_edited_analysis(
            project_id=project_id,
            analysis_data=analysis_data,
        )

        return {
            "message": "Creator-edited analysis saved successfully.",
            "project_id": project_id,
            "analysis_data": saved_analysis["analysis_data"],
            "is_creator_edited": True,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404 if str(error) == "Project not found." else 422,
            detail=str(error),
        )

    except Exception as error:
        print("Creator-edited analysis update failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not save creator-edited analysis.",
        )


# ==================================================
# 21. CREATE PRIVATE CLIENT DISCOVERY SESSION
# ==================================================

@app.post("/projects/{project_id}/client-sessions")
def create_project_client_session(
    project_id: str,
    request: ClientSessionCreate,
):
    """Create a private, expiring client discovery session."""
    try:
        return {
            "message": "Client discovery session created successfully.",
            **create_client_session(
                project_id=project_id,
                lifetime_days=request.lifetime_days,
            ),
        }
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        print("Client session creation failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not create client discovery session.",
        )


# ==================================================
# 22. REVOKE PRIVATE CLIENT DISCOVERY SESSION
# ==================================================

@app.post("/projects/{project_id}/client-sessions/{session_id}/revoke")
def revoke_project_client_session(project_id: str, session_id: str):
    """Revoke a client session belonging to a project."""
    try:
        return {
            "message": "Client discovery session revoked successfully.",
            **revoke_client_session(
                project_id=project_id,
                session_id=session_id,
            ),
        }
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        print("Client session revocation failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not revoke client discovery session.",
        )


# ==================================================
# 23. FETCH DISCOVERY QUESTIONS USING CLIENT TOKEN
# ==================================================

@app.get("/client-session/discovery-questions")
def fetch_questions_for_client_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        client_session_bearer
    ),
):
    """Return selected discovery questions to a token-authorised client."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A Bearer session token is required.",
        )

    token = credentials.credentials.strip()
    try:
        session = validate_client_session(token)
        project_id = session["project_id"]
        questions = get_project_questions(project_id)
        selected_questions = [
            question for question in questions
            if question.get("is_selected") is True
        ]
        return {
            "message": "Client discovery questions fetched successfully.",
            "project_id": project_id,
            "questions": selected_questions,
            "total": len(selected_questions),
        }
    except ValueError as error:
        raise HTTPException(status_code=401, detail=str(error))
    except Exception as error:
        print("Client discovery question fetch failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not fetch client discovery questions.",
        )


# ==================================================
# 24. FETCH SAVED CLIENT RESPONSES USING CLIENT TOKEN
# ==================================================

@app.get("/client-session/responses")
def fetch_responses_for_client_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        client_session_bearer
    ),
):
    """
    Return saved answers only for the project authorised
    by the active client discovery session.
    """

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A Bearer session token is required.",
        )

    token = credentials.credentials.strip()

    try:
        session = validate_client_session(token)
        project_id = session["project_id"]

        responses = get_client_answers_for_project(project_id)

        # Only return responses for questions selected for client discovery.
        selected_question_response = (
            supabase.table("project_questions")
            .select("id")
            .eq("project_id", project_id)
            .eq("is_selected", True)
            .execute()
        )

        selected_ids = {
            item["id"]
            for item in (selected_question_response.data or [])
        }

        selected_responses = [
            response
            for response in responses
            if response["project_question_id"] in selected_ids
        ]

        return {
            "message": "Saved client responses fetched successfully.",
            "project_id": project_id,
            "responses": selected_responses,
            "total": len(selected_responses),
            "answered": sum(
                1 for response in selected_responses
                if response["has_answer"]
            ),
        }

    except ValueError as error:
        raise HTTPException(
            status_code=401,
            detail=str(error),
        )

    except Exception as error:
        print("Fetching saved client responses failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not fetch saved client responses.",
        )

# ==================================================
# 25. FETCH CLIENT ANSWERS FOR FREELANCER REVIEW
# ==================================================

@app.get("/projects/{project_id}/client-answer-reviews")
def fetch_project_client_answer_reviews(project_id: str):
    """Fetch the latest client answers and their freelancer review status."""
    try:
        project_response = (
            supabase.table("projects")
            .select("id")
            .eq("id", project_id)
            .limit(1)
            .execute()
        )

        if not project_response.data:
            raise HTTPException(status_code=404, detail="Project not found.")

        reviews = get_client_answer_reviews(project_id)
        return {
            "message": "Client answer reviews fetched successfully.",
            "project_id": project_id,
            "reviews": reviews,
            "total": len(reviews),
            "reviewed": sum(1 for item in reviews if item["review_status"] == "Reviewed"),
            "pending": sum(1 for item in reviews if item["review_status"] == "Pending"),
            "needs_clarification": sum(1 for item in reviews if item["review_status"] == "Needs clarification"),
        }
    except HTTPException:
        raise
    except Exception as error:
        print("Fetching client answer reviews failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not fetch client answer reviews.",
        )


# ==================================================
# 26. SAVE OR UPDATE A FREELANCER CLIENT-ANSWER REVIEW
# ==================================================

@app.put("/projects/{project_id}/client-answer-reviews/{client_answer_id}")
def update_project_client_answer_review(
    project_id: str,
    client_answer_id: str,
    review_data: ClientAnswerReviewCreate,
):
    """Save a freelancer review without modifying the client's answer."""
    try:
        answer_response = (
            supabase.table("client_answers")
            .select("id, project_question_id, project_questions!inner(project_id)")
            .eq("id", client_answer_id)
            .eq("project_questions.project_id", project_id)
            .limit(1)
            .execute()
        )

        if not answer_response.data:
            raise HTTPException(
                status_code=404,
                detail="Client answer not found in this project.",
            )

        saved_review = save_client_answer_review(
            client_answer_id=client_answer_id,
            review_status=review_data.review_status,
            reviewer_note=review_data.reviewer_note,
        )

        return {
            "message": "Client answer review saved successfully.",
            "project_id": project_id,
            "review": saved_review,
        }
    except HTTPException:
        raise
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        print("Saving client answer review failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not save client answer review.",
        )


# ==================================================
# 27. GENERATE PROJECT BRIEF FOR CLIENT APPROVAL
# ==================================================

@app.post("/projects/{project_id}/generate-brief")
def generate_project_brief_for_approval(project_id: str):
    """Generate and save a new brief version as Pending approval."""
    try:
        return generate_and_save_project_brief(project_id)
    except ValueError as error:
        message = str(error)
        status_code = 404 if "not found" in message.lower() else 400
        raise HTTPException(status_code=status_code, detail=message)
    except Exception as error:
        print("Project brief generation failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not generate project brief.",
        )


# ==================================================
# 28. FETCH PENDING BRIEF USING CLIENT SESSION TOKEN
# ==================================================

@app.get("/client-session/brief")
def fetch_pending_brief_for_client_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        client_session_bearer
    ),
):
    """Return the latest pending brief for the authorised client session."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A Bearer session token is required.",
        )

    try:
        session = validate_client_session(credentials.credentials.strip())
        project_id = session["project_id"]
        brief = get_pending_client_brief(project_id)

        return {
            "message": "Pending client brief fetched successfully.",
            "project_id": project_id,
            "brief": brief,
        }
    except ValueError as error:
        message = str(error)
        status_code = (
            401 if "token" in message.lower() or "session" in message.lower()
            else 404
        )
        raise HTTPException(status_code=status_code, detail=message)
    except Exception as error:
        print("Fetching pending client brief failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not fetch pending client brief.",
        )


# ==================================================
# 28. SUBMIT CLIENT BRIEF APPROVAL USING SESSION TOKEN
# ==================================================

@app.post("/client-session/brief/approval")
def submit_client_brief_approval(
    approval_data: ClientBriefApprovalCreate,
    credentials: HTTPAuthorizationCredentials | None = Depends(
        client_session_bearer
    ),
):
    """Approve or reject only the pending brief for the authorised session."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A Bearer session token is required.",
        )

    try:
        session = validate_client_session(credentials.credentials.strip())
        project_id = session["project_id"]

        updated_brief = update_client_brief_approval(
            project_id=project_id,
            approval_status=approval_data.approval_status,
        )

        return {
            "message": f"Client brief {approval_data.approval_status.lower()} successfully.",
            "project_id": project_id,
            "brief": updated_brief,
        }
    except ValueError as error:
        message = str(error)
        status_code = (
            401 if "token" in message.lower() or "session" in message.lower()
            else 404 if "no brief" in message.lower()
            else 409
        )
        raise HTTPException(status_code=status_code, detail=message)
    except Exception as error:
        print("Submitting client brief approval failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not submit client brief approval.",
        )

# ==================================================
# 29. GENERATE REQUIREMENT UPDATE PROPOSAL FROM CLIENT ANSWER
# ==================================================

@app.post(
    "/projects/{project_id}/requirement-update-proposals"
)
def create_requirement_update_proposal(
    project_id: str,
    proposal_data: RequirementUpdateProposalCreate,
):
    """
    Interpret a saved client answer and save an AI-proposed requirement update.

    This endpoint creates a proposal only. It does not change the effective
    project analysis or approve the proposal on behalf of the client or creator.
    """
    try:
        result = generate_requirement_update_proposal(
            project_id=project_id,
            client_answer_id=proposal_data.client_answer_id,
        )

        return {
            "message": "Requirement update proposal generated successfully.",
            "project_id": project_id,
            "proposal": result,
        }
    except ValueError as error:
        message = str(error)
        status_code = 404 if "not found" in message.lower() else 400
        raise HTTPException(status_code=status_code, detail=message)
    except Exception as error:
        print("Requirement update proposal generation failed:", str(error))
        raise HTTPException(
            status_code=502,
            detail="Could not generate requirement update proposal.",
        )


# ==================================================
# 30. FETCH REQUIREMENT UPDATE PROPOSALS FOR A PROJECT
# ==================================================

@app.get(
    "/projects/{project_id}/requirement-update-proposals"
)
def fetch_requirement_update_proposals(project_id: str):
    """Fetch AI proposals and their client/creator review states."""
    try:
        proposals = get_requirement_update_proposals(project_id)
        return {
            "message": "Requirement update proposals fetched successfully.",
            "project_id": project_id,
            "proposals": proposals,
            "total": len(proposals),
        }
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        print("Fetching requirement update proposals failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not fetch requirement update proposals.",
        )



# ==================================================
# 31. CLIENT CONFIRM OR CORRECT REQUIREMENT PROPOSAL
# ==================================================

@app.post(
    "/client-session/requirement-update-proposals/{proposal_id}/confirmation"
)
def client_confirm_requirement_update(
    proposal_id: str,
    confirmation: ClientRequirementConfirmation,
    credentials: HTTPAuthorizationCredentials | None = Depends(
        client_session_bearer
    ),
):
    """Record client confirmation/correction using the private session token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A Bearer session token is required.",
        )

    try:
        session = validate_client_session(credentials.credentials.strip())
        project_id = session["project_id"]
        proposal = confirm_requirement_update(
            project_id=project_id,
            proposal_id=proposal_id,
            confirmed=confirmation.confirmed,
            client_correction=confirmation.client_correction,
        )
        return {
            "message": "Client response to requirement proposal saved.",
            "project_id": project_id,
            "proposal": proposal,
        }
    except ValueError as error:
        message = str(error)
        status_code = 404 if "not found" in message.lower() else 409
        raise HTTPException(status_code=status_code, detail=message)
    except Exception as error:
        print("Client requirement confirmation failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not save client requirement confirmation.",
        )


# ==================================================
# 32. FETCH PROPOSALS FOR THE AUTHORISED CLIENT SESSION
# ==================================================

@app.get("/client-session/requirement-update-proposals")
def fetch_client_requirement_update_proposals(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        client_session_bearer
    ),
):
    """Return requirement proposals belonging to the active client session."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A Bearer session token is required.",
        )
    try:
        session = validate_client_session(credentials.credentials.strip())
        project_id = session["project_id"]
        proposals = get_requirement_update_proposals(project_id)
        return {
            "message": "Client requirement update proposals fetched successfully.",
            "project_id": project_id,
            "proposals": proposals,
            "total": len(proposals),
        }
    except ValueError as error:
        raise HTTPException(status_code=401, detail=str(error))
    except Exception as error:
        print("Fetching client requirement proposals failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not fetch client requirement proposals.",
        )


# ==================================================
# 33. FREELANCER REVIEWS REQUIREMENT UPDATE PROPOSAL
# ==================================================

@app.put(
    "/projects/{project_id}/requirement-update-proposals/{proposal_id}/review"
)
def creator_review_requirement_update(
    project_id: str,
    proposal_id: str,
    review: RequirementUpdateReview,
):
    """Creator approves, rejects or requests clarification for a proposal."""
    try:
        proposal = review_requirement_update_proposal(
            project_id=project_id,
            proposal_id=proposal_id,
            creator_review_status=review.creator_review_status,
            creator_note=review.creator_note,
            final_requirement=review.final_requirement,
        )
        return {
            "message": "Creator requirement proposal review saved.",
            "project_id": project_id,
            "proposal": proposal,
        }
    except ValueError as error:
        message = str(error)
        status_code = 404 if "not found" in message.lower() else 409
        raise HTTPException(status_code=status_code, detail=message)
    except Exception as error:
        print("Creator requirement proposal review failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not save creator requirement proposal review.",
        )


# ==================================================
# 34. EXPORT LATEST PROJECT BRIEF AS PDF
# ==================================================

@app.get("/projects/{project_id}/brief/export/pdf")
def export_project_brief_pdf(project_id: str):
    """Download the latest saved project brief as a PDF document."""
    try:
        saved_brief = get_latest_saved_brief(project_id)
        pdf_bytes = render_brief_pdf(saved_brief["brief_content"])
        project_name = saved_brief.get("project_name") or "BriefReady_Project"
        safe_name = "".join(
            char if char.isalnum() or char in ("-", "_") else "_"
            for char in project_name
        ).strip("_") or "BriefReady_Project"
        filename = f"{safe_name}_brief_v{saved_brief['version']}.pdf"

        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            },
        )
    except ValueError as error:
        message = str(error)
        status_code = 404 if "not found" in message.lower() else 400
        raise HTTPException(status_code=status_code, detail=message)
    except Exception as error:
        print("PDF brief export failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not export project brief as PDF.",
        )


# ==================================================
# 35. EXPORT LATEST PROJECT BRIEF AS DOCX
# ==================================================

@app.get("/projects/{project_id}/brief/export/docx")
def export_project_brief_docx(project_id: str):
    """Download the latest saved project brief as an editable Word document."""
    try:
        saved_brief = get_latest_saved_brief(project_id)
        docx_bytes = render_brief_docx(saved_brief["brief_content"])
        project_name = saved_brief.get("project_name") or "BriefReady_Project"
        safe_name = "".join(
            char if char.isalnum() or char in ("-", "_") else "_"
            for char in project_name
        ).strip("_") or "BriefReady_Project"
        filename = f"{safe_name}_brief_v{saved_brief['version']}.docx"

        return StreamingResponse(
            BytesIO(docx_bytes),
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            },
        )
    except ValueError as error:
        message = str(error)
        status_code = 404 if "not found" in message.lower() else 400
        raise HTTPException(status_code=status_code, detail=message)
    except Exception as error:
        print("DOCX brief export failed:", str(error))
        raise HTTPException(
            status_code=500,
            detail="Could not export project brief as DOCX.",
        )

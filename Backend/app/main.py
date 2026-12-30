
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, model_validator

from app.database import supabase

from app.schemas.project import ProjectCreate
from app.schemas.answers import ClientAnswerCreate
from app.schemas.analysis import RequirementAnalysis, RequirementReviewCreate

from app.services.analysis_service import analyse_requirements
from app.services.question_bank_service import fetch_question_bank

from app.services.question_matching_service import (
    generate_complete_question_list,
)
from app.services.requirement_review_service import (
    save_requirement_review,
    get_project_requirement_reviews,
    save_creator_edited_analysis,
)
from app.services.client_answer_service import submit_client_answer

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


# ==================================================
# 2. FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="BriefReady API",
    description="AI-assisted project briefing and discovery platform",
    version="1.0.0",
)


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
        project_data = {
            "project_name": project.project_name,
            "original_request": project.original_request,
            "additional_context": project.additional_context,
            "domain": project.domain,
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
):

    try:
        result = submit_client_answer(
            project_question_id=project_question_id,
            answer=answer_data.model_dump(mode="json"),
        )

        return {
            "message": "Client answer saved successfully.",
            **result,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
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
        description="Optional project category filter",
    ),
):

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

        if project_category:
            query = query.eq(
                "project_category",
                project_category,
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

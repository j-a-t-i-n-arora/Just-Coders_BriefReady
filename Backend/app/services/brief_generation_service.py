
from datetime import datetime, timezone
from typing import Any

from app.database import supabase

from app.services.requirement_review_service import (
    get_effective_analysis,
    get_project_requirement_reviews,
)

from app.services.client_answer_service import (
    get_client_answers_for_project,
)

from app.services.client_answer_review_service import (
    get_client_answer_reviews,
)


# ==================================================
# 1. PROJECT DATA
# ==================================================

def get_project_details(project_id: str) -> dict:
    """Fetch the project details required for brief generation."""

    response = (
        supabase.table("projects")
        .select("*")
        .eq("id", project_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("Project not found.")

    return response.data[0]


# ==================================================
# 2. REQUIREMENT DATA
# ==================================================

def build_requirement_sections(
    project_id: str,
) -> dict[str, list[dict]]:
    """
    Build requirement sections using the effective analysis
    and saved freelancer reviews.

    Creator-reviewed statuses take precedence over AI statuses.
    """

    review_data = get_project_requirement_reviews(project_id)

    requirements = review_data.get("requirements", [])

    confirmed = []
    unclear = []
    missing = []

    for item in requirements:

        status = item.get("reviewed_status")

        requirement = {
            "requirement": item.get("requirement_text"),
            "status": status,
            "priority": item.get("reviewed_priority"),
            "source_quote": item.get("source_quote"),
            "reason": item.get("reason"),
            "clarification_question": item.get(
                "clarification_question"
            ),
            "creator_reviewed": item.get("is_reviewed", False),
            "creator_note": item.get("reviewer_note"),
        }

        if status == "Confirmed":
            confirmed.append(requirement)

        elif status == "Unclear":
            unclear.append(requirement)

        elif status == "Missing":
            missing.append(requirement)

    return {
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
    }


# ==================================================
# 3. CLIENT DISCOVERY RESPONSES
# ==================================================

def build_client_discovery_section(
    project_id: str,
) -> list[dict]:
    """
    Fetch the latest client answers and their freelancer reviews.
    Original client answers are not modified.
    """

    answers = get_client_answers_for_project(project_id)

    reviews = get_client_answer_reviews(project_id)

    review_lookup = {
        item["client_answer_id"]: item
        for item in reviews
        if item.get("client_answer_id")
    }

    discovery_responses = []

    for answer in answers:

        if not answer.get("has_answer"):
            continue

        answer_review = None

        for review in reviews:
            if review.get("project_question_id") == answer.get(
                "project_question_id"
            ):
                answer_review = review
                break

        discovery_responses.append({
            "project_question_id": answer.get(
                "project_question_id"
            ),
            "question_id": answer.get("question_id"),
            "answer": answer.get("answer"),
            "answer_data": answer.get("answer_data"),
            "answered_at": answer.get("answered_at"),
            "freelancer_review": {
                "status": (
                    answer_review.get("review_status")
                    if answer_review
                    else "Pending"
                ),
                "note": (
                    answer_review.get("reviewer_note")
                    if answer_review
                    else None
                ),
            },
        })

    return discovery_responses


# ==================================================
# 4. VISUAL PREFERENCES
# ==================================================

def extract_visual_preferences(
    discovery_responses: list[dict],
) -> list[dict]:
    """
    Extract client visual feedback and combination instructions.

    A visual preference is recorded as a preference, not as
    an automatically approved final design specification.
    """

    visual_preferences = []

    for response in discovery_responses:

        answer_data = response.get("answer_data") or {}

        if not isinstance(answer_data, dict):
            continue

        feedback_items = answer_data.get("visual_feedback", [])

        if not isinstance(feedback_items, list):
            feedback_items = []

        for feedback in feedback_items:

            if not isinstance(feedback, dict):
                continue

            visual_preferences.append({
                "project_question_id": response.get(
                    "project_question_id"
                ),
                "sample_id": feedback.get("sample_id"),
                "feedback": feedback.get("feedback"),
                "liked_elements": feedback.get(
                    "liked_elements", []
                ),
                "disliked_elements": feedback.get(
                    "disliked_elements", []
                ),
                "explanation": feedback.get("explanation"),
                "is_client_confirmed": answer_data.get(
                    "confirmed", False
                ),
            })

        combination_instructions = answer_data.get(
            "combination_instructions"
        )

        if combination_instructions:
            visual_preferences.append({
                "project_question_id": response.get(
                    "project_question_id"
                ),
                "type": "combination_instructions",
                "instructions": combination_instructions,
                "is_client_confirmed": answer_data.get(
                    "confirmed", False
                ),
            })

        if answer_data.get("rejected_all") is True:
            visual_preferences.append({
                "project_question_id": response.get(
                    "project_question_id"
                ),
                "type": "rejected_all_visual_options",
                "description": (
                    "The client rejected all presented visual options."
                ),
            })

    return visual_preferences


# ==================================================
# 5. BUILD EDITABLE PROJECT BRIEF
# ==================================================

def build_project_brief(project_id: str) -> dict:
    """
    Build a structured editable project brief.

    AI suggestions and unresolved requirements remain separate
    from confirmed project scope.
    """

    project = get_project_details(project_id)

    analysis = get_effective_analysis(project_id)

    requirement_sections = build_requirement_sections(project_id)

    discovery_responses = build_client_discovery_section(
        project_id
    )

    visual_preferences = extract_visual_preferences(
        discovery_responses
    )

    # Only creator-reviewed Confirmed requirements are treated
    # as confirmed scope in the generated brief.
    confirmed_requirements = requirement_sections["confirmed"]

    domain = project.get("domain") or "Other"
    domain_guidance = {
        "Web": {
            "focus_areas": [
                "Page and navigation structure",
                "Responsive behaviour and supported browsers",
                "Content management and content responsibilities",
                "Forms, integrations and data handling",
                "Accessibility, SEO and performance",
                "Hosting, deployment and maintenance",
            ],
            "acceptance_criteria_examples": [
                "Agreed pages and navigation are implemented and reviewed.",
                "Layouts are checked at the agreed viewport sizes and browsers.",
                "Forms and agreed integrations pass their defined test cases.",
                "Accessibility and performance targets are agreed before sign-off.",
            ],
        },
        "Mobile": {
            "focus_areas": [
                "Target platforms and supported device versions",
                "Screen flows and navigation",
                "Device permissions and hardware features",
                "Authentication, data storage and security",
                "Offline behaviour and push notifications, if required",
                "Testing and app-store distribution responsibilities",
            ],
            "acceptance_criteria_examples": [
                "Agreed user flows work on the target platforms and devices.",
                "Permission prompts and device features behave as approved.",
                "Offline and notification behaviour is tested when included in scope.",
                "Release and store-submission responsibilities are agreed.",
            ],
        },
        "Branding": {
            "focus_areas": [
                "Target audience, positioning and brand personality",
                "Logo and visual identity deliverables",
                "Colour palette and typography",
                "Brand guidelines and usage rules",
                "Required applications such as social, print or digital assets",
                "Editable source files, formats and handover",
            ],
            "acceptance_criteria_examples": [
                "Approved identity assets match the confirmed creative direction.",
                "Required logo variations and file formats are supplied.",
                "Colour and typography specifications are documented.",
                "Agreed brand applications and handover files are delivered.",
            ],
        },
    }.get(domain, {
        "focus_areas": ["Confirm the project-specific scope and delivery context."],
        "acceptance_criteria_examples": [
            "Acceptance criteria must be defined and confirmed by the project creator and client."
        ],
    })

    unresolved_requirements = (
        requirement_sections["unclear"]
        + requirement_sections["missing"]
    )

    brief_content = {
        "project_overview": {
            "project_name": project.get("project_name"),
            "domain": project.get("domain"),
            "project_summary": analysis.get("project_summary"),
            "original_client_request": project.get(
                "original_request"
            ),
            "additional_context": project.get(
                "additional_context"
            ),
        },

        "domain_delivery_guidance": {
            "domain": domain,
            "focus_areas": domain_guidance["focus_areas"],
            "acceptance_criteria_examples": domain_guidance[
                "acceptance_criteria_examples"
            ],
            "note": (
                "These are domain-specific planning prompts, not "
                "automatically approved requirements. Confirm applicability "
                "with the client before adding them to agreed scope."
            ),
        },

        "agreed_scope": {
            "description": (
                "Requirements currently classified as Confirmed "
                "after applying the freelancer's saved reviews."
            ),
            "requirements": confirmed_requirements,
        },

        "deliverables_checklist": [
            {
                "deliverable": item["requirement"],
                "priority": item["priority"],
                "status": "To be delivered",
                "acceptance_criteria": (
                    "To be defined and confirmed by the project "
                    "creator and client."
                ),
            }
            for item in confirmed_requirements
        ],

        "client_discovery": {
            "responses": discovery_responses,
            "visual_preferences": visual_preferences,
        },

        "unresolved_requirements": {
            "description": (
                "These items need further clarification. "
                "They must not be treated as agreed scope."
            ),
            "requirements": unresolved_requirements,
        },

        "contradictions": analysis.get("contradictions", []),

        "potential_conflicts": analysis.get(
            "potential_conflicts", []
        ),

        "approval_information": {
            "status": "Pending",
            "client_approval_required": True,
            "creator_review_required": True,
            "is_legal_signature": False,
        },

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    return brief_content


# ==================================================
# 6. SAVE BRIEF TO SUPABASE
# ==================================================

def generate_and_save_project_brief(
    project_id: str,
) -> dict:
    """
    Generate the project brief and save it as Pending approval.

    A new version is created each time this function is called.
    """

    # Verify project exists.
    get_project_details(project_id)

    # Build the structured brief.
    brief_content = build_project_brief(project_id)

    # Determine the next version number.
    latest_response = (
        supabase.table("generated_briefs")
        .select("version")
        .eq("project_id", project_id)
        .order("version", desc=True)
        .limit(1)
        .execute()
    )

    if latest_response.data:
        latest_version = latest_response.data[0].get(
            "version", 0
        )
        next_version = int(latest_version) + 1
    else:
        next_version = 1

    # Save the generated brief.
    save_response = (
        supabase.table("generated_briefs")
        .insert({
            "project_id": project_id,
            "brief_content": brief_content,
            "version": next_version,
            "approval_status": "Pending",
        })
        .execute()
    )

    if not save_response.data:
        raise RuntimeError(
            "Generated project brief could not be saved."
        )

    saved_brief = save_response.data[0]

    return {
        "message": "Project brief generated successfully.",
        "project_id": project_id,
        "brief_id": saved_brief.get("id"),
        "version": saved_brief.get("version"),
        "approval_status": saved_brief.get(
            "approval_status"
        ),
        "brief_content": saved_brief.get("brief_content"),
    }


# ==================================================
# 7. FETCH LATEST SAVED BRIEF FOR EXPORT
# ==================================================

def get_latest_saved_brief(project_id: str) -> dict:
    """Fetch the newest saved brief version for a project."""
    project = get_project_details(project_id)

    response = (
        supabase.table("generated_briefs")
        .select("id, project_id, brief_content, version, approval_status, created_at")
        .eq("project_id", project_id)
        .order("version", desc=True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("No generated brief found for this project.")

    saved = response.data[0]
    content = saved.get("brief_content")
    if not isinstance(content, dict):
        raise ValueError("The saved brief content is invalid.")

    return {
        **saved,
        "project_name": project.get("project_name") or "BriefReady Project",
    }


# ==================================================
# 8. DOCUMENT FORMATTING HELPERS
# ==================================================

def _display_label(value: str) -> str:
    return value.replace("_", " ").strip().title()


def _flatten_value(value: Any) -> str:
    if value is None:
        return "Not provided"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, (str, int, float)):
        return str(value)
    return ""


def _add_docx_value(document, label: str, value: Any, level: int = 0):
    """Recursively add JSON-like brief content to a Word document."""
    from docx.shared import Pt

    if isinstance(value, dict):
        if label:
            document.add_heading(label, level=min(max(level, 1), 3))
        for key, child in value.items():
            _add_docx_value(document, _display_label(str(key)), child, level + 1)
    elif isinstance(value, list):
        if label:
            document.add_heading(label, level=min(max(level, 1), 3))
        if not value:
            document.add_paragraph("None recorded.")
        for item in value:
            if isinstance(item, dict):
                paragraph = document.add_paragraph(style="List Bullet")
                paragraph.add_run(
                    item.get("requirement")
                    or item.get("deliverable")
                    or item.get("description")
                    or "Item"
                ).bold = True
                for key, child in item.items():
                    if key in {"requirement", "deliverable", "description"}:
                        continue
                    if isinstance(child, (dict, list)):
                        _add_docx_value(document, _display_label(str(key)), child, level + 1)
                    else:
                        paragraph.add_run(
                            f"\n{_display_label(str(key))}: {_flatten_value(child)}"
                        )
            elif isinstance(item, (dict, list)):
                _add_docx_value(document, "", item, level + 1)
            else:
                document.add_paragraph(_flatten_value(item), style="List Bullet")
    else:
        paragraph = document.add_paragraph()
        if label:
            run = paragraph.add_run(f"{label}: ")
            run.bold = True
        paragraph.add_run(_flatten_value(value))


# ==================================================
# 9. RENDER SAVED BRIEF AS EDITABLE DOCX
# ==================================================

def render_brief_docx(brief_content: dict) -> bytes:
    """Render structured saved brief content into an editable DOCX file."""
    from io import BytesIO
    from docx import Document
    from docx.shared import Inches, Pt

    if not isinstance(brief_content, dict):
        raise ValueError("The saved brief content is invalid.")

    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)

    styles = document.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = Pt(10)

    overview = brief_content.get("project_overview") or {}
    project_name = overview.get("project_name") or "Project Brief"
    document.add_heading(str(project_name), 0)
    document.add_paragraph("BriefReady — Project Brief")
    document.add_paragraph(
        f"Domain: {overview.get('domain') or 'Not specified'}"
    )

    # Keep the approved/agreed scope and unresolved items visibly separate.
    ordered_sections = [
        ("Project Overview", {
            key: value for key, value in overview.items()
            if key not in {"project_name", "domain"}
        }),
        ("Agreed Scope", brief_content.get("agreed_scope", {})),
        ("Deliverables Checklist", brief_content.get("deliverables_checklist", [])),
        ("Client Discovery", brief_content.get("client_discovery", {})),
        ("Unresolved Requirements", brief_content.get("unresolved_requirements", {})),
        ("Contradictions", brief_content.get("contradictions", [])),
        ("Potential Conflicts", brief_content.get("potential_conflicts", [])),
        ("Approval Information", brief_content.get("approval_information", {})),
    ]

    for heading, content in ordered_sections:
        document.add_heading(heading, level=1)
        if isinstance(content, dict):
            for key, value in content.items():
                _add_docx_value(document, _display_label(str(key)), value, 2)
        else:
            _add_docx_value(document, "", content, 2)

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


# ==================================================
# 10. RENDER SAVED BRIEF AS PDF
# ==================================================

def render_brief_pdf(brief_content: dict) -> bytes:
    """Render structured saved brief content into a readable PDF file."""
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
    )

    if not isinstance(brief_content, dict):
        raise ValueError("The saved brief content is invalid.")

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=str(
            (brief_content.get("project_overview") or {}).get(
                "project_name", "BriefReady Project Brief"
            )
        ),
        author="BriefReady",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="BriefSection",
        parent=styles["Heading1"],
        fontSize=15,
        leading=19,
        spaceBefore=12,
        spaceAfter=7,
        textColor=colors.HexColor("#20324A"),
    ))
    styles.add(ParagraphStyle(
        name="BriefSubsection",
        parent=styles["Heading2"],
        fontSize=11,
        leading=14,
        spaceBefore=7,
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="BriefBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=12,
        alignment=TA_LEFT,
        spaceAfter=4,
    ))

    story = []
    overview = brief_content.get("project_overview") or {}
    title = escape(str(overview.get("project_name") or "Project Brief"))
    story.append(Paragraph(title, styles["Title"]))
    story.append(Paragraph("BriefReady — Project Brief", styles["BriefBody"]))
    story.append(Paragraph(
        f"Domain: {escape(str(overview.get('domain') or 'Not specified'))}",
        styles["BriefBody"],
    ))
    story.append(Spacer(1, 8))

    def add_value(label: str, value: Any, depth: int = 0):
        if isinstance(value, dict):
            if label:
                story.append(Paragraph(
                    escape(label), styles["BriefSubsection"]
                ))
            for key, child in value.items():
                add_value(_display_label(str(key)), child, depth + 1)
        elif isinstance(value, list):
            if label:
                story.append(Paragraph(
                    escape(label), styles["BriefSubsection"]
                ))
            if not value:
                story.append(Paragraph("None recorded.", styles["BriefBody"]))
            for item in value:
                if isinstance(item, dict):
                    primary = (
                        item.get("requirement")
                        or item.get("deliverable")
                        or item.get("description")
                    )
                    if primary:
                        story.append(Paragraph(
                            "• " + escape(str(primary)),
                            styles["BriefBody"],
                        ))
                    for key, child in item.items():
                        if key in {"requirement", "deliverable", "description"}:
                            continue
                        if isinstance(child, (dict, list)):
                            add_value(_display_label(str(key)), child, depth + 1)
                        else:
                            story.append(Paragraph(
                                f"<b>{escape(_display_label(str(key)))}</b>: "
                                f"{escape(_flatten_value(child))}",
                                styles["BriefBody"],
                            ))
                elif isinstance(item, (dict, list)):
                    add_value("", item, depth + 1)
                else:
                    story.append(Paragraph(
                        "• " + escape(_flatten_value(item)),
                        styles["BriefBody"],
                    ))
        else:
            story.append(Paragraph(
                f"<b>{escape(label)}:</b> {escape(_flatten_value(value))}"
                if label else escape(_flatten_value(value)),
                styles["BriefBody"],
            ))

    ordered_sections = [
        ("Project Overview", {
            key: value for key, value in overview.items()
            if key not in {"project_name", "domain"}
        }),
        ("Agreed Scope", brief_content.get("agreed_scope", {})),
        ("Deliverables Checklist", brief_content.get("deliverables_checklist", [])),
        ("Client Discovery", brief_content.get("client_discovery", {})),
        ("Unresolved Requirements", brief_content.get("unresolved_requirements", {})),
        ("Contradictions", brief_content.get("contradictions", [])),
        ("Potential Conflicts", brief_content.get("potential_conflicts", [])),
        ("Approval Information", brief_content.get("approval_information", {})),
    ]

    for heading, content in ordered_sections:
        story.append(Paragraph(escape(heading), styles["BriefSection"]))
        if isinstance(content, dict):
            for key, value in content.items():
                add_value(_display_label(str(key)), value, 1)
        else:
            add_value("", content, 1)

    document.build(story)
    return buffer.getvalue()

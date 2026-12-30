
import json
import re

from app.database import supabase

from app.services.analysis_service import (
    gemini_client,
    groq_client,
    openrouter_client,
    GEMINI_MODEL,
    GROQ_MODEL,
    OPENROUTER_MODEL,
)


# ==================================================
# 1. JSON RESPONSE PARSER
# ==================================================

def _extract_json(response_text: str) -> dict:
    if not response_text or not response_text.strip():
        raise ValueError("AI returned an empty response.")

    cleaned_text = response_text.strip()

    # Remove Markdown code fences if the model returns them.
    cleaned_text = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned_text,
        flags=re.IGNORECASE,
    )

    cleaned_text = re.sub(
        r"\s*```$",
        "",
        cleaned_text,
    )

    try:
        result = json.loads(cleaned_text)
    except json.JSONDecodeError:
        # Try extracting the first JSON object.
        match = re.search(r"\{.*\}", cleaned_text, re.DOTALL)

        if not match:
            raise ValueError("AI response did not contain valid JSON.")

        result = json.loads(match.group(0))

    if not isinstance(result, dict):
        raise ValueError("AI response must be a JSON object.")

    return result


# ==================================================
# 2. GEMINI PROVIDER
# ==================================================

def _call_gemini(prompt: str) -> dict:
    response = gemini_client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
    )

    return _extract_json(response.text)


# ==================================================
# 3. OPENAI-COMPATIBLE PROVIDERS
# ==================================================

def _call_openai_compatible(
    client,
    model: str,
    prompt: str,
) -> dict:

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a careful requirement analyst. "
                    "Return only valid JSON. Never invent client "
                    "decisions or silently approve requirements."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )

    content = response.choices[0].message.content

    return _extract_json(content)


# ==================================================
# 4. AI PROVIDER FALLBACK
# ==================================================

def _interpret_with_ai(prompt: str) -> dict:
    errors = []

    providers = [
        (
            "Gemini",
            lambda: _call_gemini(prompt),
        ),
        (
            "Groq",
            lambda: _call_openai_compatible(
                groq_client,
                GROQ_MODEL,
                prompt,
            ),
        ),
        (
            "OpenRouter",
            lambda: _call_openai_compatible(
                openrouter_client,
                OPENROUTER_MODEL,
                prompt,
            ),
        ),
    ]

    for provider_name, provider_call in providers:
        try:
            result = provider_call()

            if not isinstance(result, dict):
                raise ValueError("Invalid AI response format.")

            result["_provider"] = provider_name

            return result

        except Exception as error:
            errors.append(
                f"{provider_name}: {str(error)}"
            )

    raise RuntimeError(
        "All AI providers failed. "
        + " | ".join(errors)
    )


# ==================================================
# 5. FETCH AND VALIDATE PROJECT
# ==================================================

def _get_project(project_id: str) -> dict:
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
# 6. FETCH CLIENT ANSWER AND QUESTION CONTEXT
# ==================================================

def _get_client_answer_context(
    project_id: str,
    client_answer_id: str,
) -> dict:

    answer_response = (
        supabase.table("client_answers")
        .select("*")
        .eq("id", client_answer_id)
        .limit(1)
        .execute()
    )

    if not answer_response.data:
        raise ValueError("Client answer not found.")

    answer = answer_response.data[0]

    project_question_response = (
        supabase.table("project_questions")
        .select("*")
        .eq("id", answer["project_question_id"])
        .limit(1)
        .execute()
    )

    if not project_question_response.data:
        raise ValueError("Related project question not found.")

    project_question = project_question_response.data[0]

    if project_question.get("project_id") != project_id:
        raise ValueError(
            "Client answer does not belong to this project."
        )

    question_text = None

    question_id = project_question.get("question_id")

    if question_id:
        question_response = (
            supabase.table("question_bank")
            .select("client_question, freelancer_question")
            .eq("id", question_id)
            .limit(1)
            .execute()
        )

        if question_response.data:
            question = question_response.data[0]

            question_text = (
                question.get("client_question")
                or question.get("freelancer_question")
            )

    return {
        "answer": answer,
        "project_question": project_question,
        "question_text": question_text,
    }


# ==================================================
# 7. BUILD AI PROMPT
# ==================================================

def _build_prompt(
    project: dict,
    answer_context: dict,
) -> str:

    answer = answer_context["answer"]

    answer_text = answer.get("answer_text")

    answer_data = answer.get("answer_data")

    question_text = answer_context.get("question_text")

    context = {
        "project_name": project.get("project_name"),
        "domain": project.get("domain"),
        "original_request": project.get("original_request"),
        "additional_context": project.get("additional_context"),
        "client_question": question_text,
        "client_answer_text": answer_text,
        "client_answer_data": answer_data,
    }

    return f"""
You are analysing a client's answer in BriefReady.

Your task is to propose a possible requirement update.

PROJECT AND CLIENT CONTEXT:
{json.dumps(context, indent=2, ensure_ascii=False, default=str)}

RULES:

1. Only use information supported by the original request,
   project context, question and client answer.

2. Never invent a client preference, feature, deadline,
   budget or business decision.

3. If the client answer clearly introduces a new requirement,
   use update_type "add".

4. If the client answer clearly changes or clarifies an
   existing requirement, use update_type "update".

5. For update_type "update", existing_requirement must identify
   the existing requirement being changed.

6. If the answer does not provide enough information,
   keep proposed_status as "Unclear".

7. Use "Confirmed" only when the client explicitly states
   the requirement as a definite preference or decision.
   This is still an AI proposal and does not mean that
   the client has formally confirmed this proposal.

8. Use "Missing" only when the answer identifies a relevant
   requirement that remains unspecified.

9. Priority must be High, Medium or Low.

10. Do not claim that a proposal has been approved.
    Do not change the original request.

11. Return ONLY a JSON object in this exact structure:

{{
  "update_type": "add",
  "existing_requirement": null,
  "proposed_requirement": "Clear requirement written in plain language",
  "proposed_status": "Unclear",
  "proposed_priority": "Medium",
  "proposed_reason": "Explain which client answer supports this proposal."
}}
"""


# ==================================================
# 8. VALIDATE AI PROPOSAL
# ==================================================

def _validate_ai_proposal(result: dict) -> dict:
    update_type = result.get("update_type")

    if update_type not in {"add", "update"}:
        raise ValueError("AI returned an invalid update type.")

    proposed_requirement = result.get("proposed_requirement")

    if not isinstance(proposed_requirement, str):
        raise ValueError("AI did not provide a valid requirement.")

    proposed_requirement = proposed_requirement.strip()

    if len(proposed_requirement) < 3:
        raise ValueError("Proposed requirement is too short.")

    existing_requirement = result.get("existing_requirement")

    if existing_requirement is not None:
        if not isinstance(existing_requirement, str):
            raise ValueError("Existing requirement must be text.")

        existing_requirement = existing_requirement.strip() or None

    if update_type == "update" and not existing_requirement:
        raise ValueError(
            "Existing requirement is required for an update."
        )

    if update_type == "add":
        existing_requirement = None

    proposed_status = result.get("proposed_status", "Unclear")

    if proposed_status not in {
        "Confirmed",
        "Unclear",
        "Missing",
    }:
        proposed_status = "Unclear"

    proposed_priority = result.get("proposed_priority", "Medium")

    if proposed_priority not in {
        "High",
        "Medium",
        "Low",
    }:
        proposed_priority = "Medium"

    proposed_reason = result.get("proposed_reason")

    if proposed_reason is not None:
        if not isinstance(proposed_reason, str):
            proposed_reason = None
        else:
            proposed_reason = proposed_reason.strip() or None

    return {
        "update_type": update_type,
        "existing_requirement": existing_requirement,
        "proposed_requirement": proposed_requirement,
        "proposed_status": proposed_status,
        "proposed_priority": proposed_priority,
        "proposed_reason": proposed_reason,
    }


# ==================================================
# 9. GENERATE AND SAVE REQUIREMENT UPDATE PROPOSAL
# ==================================================

def generate_requirement_update_proposal(
    project_id: str,
    client_answer_id: str,
) -> dict:

    project = _get_project(project_id)

    answer_context = _get_client_answer_context(
        project_id=project_id,
        client_answer_id=client_answer_id,
    )

    # Prevent duplicate proposals for the same client answer.
    existing_response = (
        supabase.table("requirement_update_proposals")
        .select("*")
        .eq("client_answer_id", client_answer_id)
        .limit(1)
        .execute()
    )

    if existing_response.data:
        existing_proposal = existing_response.data[0]

        if existing_proposal.get("project_id") != project_id:
            raise ValueError(
                "Existing proposal belongs to another project."
            )

        return existing_proposal

    prompt = _build_prompt(
        project=project,
        answer_context=answer_context,
    )

    ai_result = _interpret_with_ai(prompt)

    provider_name = ai_result.pop("_provider", "Unknown")

    validated_proposal = _validate_ai_proposal(ai_result)

    proposal_data = {
        "project_id": project_id,
        "client_answer_id": client_answer_id,
        "update_type": validated_proposal["update_type"],
        "existing_requirement": validated_proposal[
            "existing_requirement"
        ],
        "proposed_requirement": validated_proposal[
            "proposed_requirement"
        ],
        "proposed_status": validated_proposal["proposed_status"],
        "proposed_priority": validated_proposal["proposed_priority"],
        "proposed_reason": validated_proposal["proposed_reason"],
        "client_confirmed": False,
        "creator_review_status": "Pending",
    }

    save_response = (
        supabase.table("requirement_update_proposals")
        .insert(proposal_data)
        .execute()
    )

    if not save_response.data:
        raise RuntimeError(
            "Requirement update proposal could not be saved."
        )

    saved_proposal = save_response.data[0]

    saved_proposal["ai_provider"] = provider_name

    return saved_proposal


# ==================================================
# 10. FETCH REQUIREMENT UPDATE PROPOSALS
# ==================================================

def get_requirement_update_proposals(
    project_id: str,
) -> list:

    _get_project(project_id)

    response = (
        supabase.table("requirement_update_proposals")
        .select("*")
        .eq("project_id", project_id)
        .order("created_at", desc=True)
        .execute()
    )

    return response.data or []


# ==================================================
# 11. CLIENT CONFIRMATION OR CORRECTION
# ==================================================

def confirm_requirement_update(
    project_id: str,
    proposal_id: str,
    confirmed: bool,
    client_correction: str | None = None,
) -> dict:
    """Record the client's explicit confirmation or correction."""
    from datetime import datetime, timezone

    proposal_response = (
        supabase.table("requirement_update_proposals")
        .select("*")
        .eq("id", proposal_id)
        .eq("project_id", project_id)
        .limit(1)
        .execute()
    )
    if not proposal_response.data:
        raise ValueError("Requirement update proposal not found.")

    proposal = proposal_response.data[0]
    if proposal.get("creator_review_status") != "Pending":
        raise ValueError("This proposal has already been reviewed by the creator.")

    correction = (client_correction or "").strip() or None
    if not confirmed and not correction:
        raise ValueError("A client correction is required when not confirming.")

    update_data = {
        "client_confirmed": True,
        "client_correction": correction,
        "client_confirmed_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    response = (
        supabase.table("requirement_update_proposals")
        .update(update_data)
        .eq("id", proposal_id)
        .eq("project_id", project_id)
        .execute()
    )
    if not response.data:
        raise RuntimeError("Client confirmation could not be saved.")
    return response.data[0]


# ==================================================
# 12. CREATOR REVIEW AND APPLY APPROVED REQUIREMENT
# ==================================================

def _apply_approved_requirement(
    project_id: str,
    proposal: dict,
    final_requirement: str,
) -> dict:
    """
    Apply a creator-approved, client-confirmed proposal to the effective
    creator-edited analysis. Original AI analysis is never overwritten.
    """
    from app.schemas.analysis import RequirementAnalysis
    from app.services.requirement_review_service import (
        get_effective_analysis,
        save_creator_edited_analysis,
    )

    analysis = get_effective_analysis(project_id)
    if not isinstance(analysis, dict):
        raise ValueError("Effective project analysis is invalid.")

    categories = ("confirmed", "unclear", "missing")
    update_type = proposal.get("update_type")
    existing_requirement = proposal.get("existing_requirement")

    # Copy category lists to avoid mutating the fetched object in place.
    for category in categories:
        if not isinstance(analysis.get(category), list):
            analysis[category] = []

    carried_item = None
    if update_type == "update":
        for category in categories:
            for item in analysis[category]:
                if (
                    isinstance(item, dict)
                    and item.get("requirement", "").strip()
                    == (existing_requirement or "").strip()
                ):
                    carried_item = dict(item)
                    break
            if carried_item:
                break

        if carried_item is None:
            raise ValueError(
                "The existing requirement was not found in the effective analysis."
            )

        for category in categories:
            analysis[category] = [
                item for item in analysis[category]
                if not (
                    isinstance(item, dict)
                    and item.get("requirement", "").strip()
                    == (existing_requirement or "").strip()
                )
            ]

    # A human-approved discovery requirement is placed in the confirmed list.
    # source_quote remains null because a discovery answer is not a quote from
    # the original request; the reason records its provenance.
    new_item = {
        "requirement": final_requirement,
        "status": "Confirmed",
        "source_quote": None,
        "reason": (
            "Client-confirmed discovery response and creator-approved "
            "requirement update."
        ),
        "priority": proposal.get("proposed_priority") or "Medium",
        "confidence": 0.0,
        "clarification_question": None,
    }

    # Avoid adding an exact duplicate.
    analysis["confirmed"] = [
        item for item in analysis["confirmed"]
        if not (
            isinstance(item, dict)
            and item.get("requirement", "").strip().casefold()
            == final_requirement.strip().casefold()
        )
    ]
    analysis["confirmed"].append(new_item)

    validated = RequirementAnalysis.model_validate(analysis)
    saved = save_creator_edited_analysis(
        project_id=project_id,
        analysis_data=validated,
    )
    return saved.get("analysis_data", saved)


def review_requirement_update_proposal(
    project_id: str,
    proposal_id: str,
    creator_review_status: str,
    creator_note: str | None = None,
    final_requirement: str | None = None,
) -> dict:
    """Save creator decision; only apply when client-confirmed and approved."""
    from datetime import datetime, timezone

    proposal_response = (
        supabase.table("requirement_update_proposals")
        .select("*")
        .eq("id", proposal_id)
        .eq("project_id", project_id)
        .limit(1)
        .execute()
    )
    if not proposal_response.data:
        raise ValueError("Requirement update proposal not found.")

    proposal = proposal_response.data[0]
    if proposal.get("creator_review_status") != "Pending":
        raise ValueError("This proposal has already received a creator decision.")

    if creator_review_status == "Approved":
        if not proposal.get("client_confirmed"):
            raise ValueError(
                "The client must confirm or correct the proposal before creator approval."
            )
        final_text = (final_requirement or proposal.get("client_correction")
                      or proposal.get("proposed_requirement") or "").strip()
        if not final_text:
            raise ValueError("Final requirement cannot be empty.")

        # Save analysis first. If it fails, proposal remains pending.
        _apply_approved_requirement(project_id, proposal, final_text)
    else:
        final_text = (final_requirement or "").strip() or None

    now = datetime.now(timezone.utc).isoformat()
    update_data = {
        "creator_review_status": creator_review_status,
        "creator_note": (creator_note or "").strip() or None,
        "final_requirement": final_text,
        "reviewed_at": now,
        "updated_at": now,
    }
    response = (
        supabase.table("requirement_update_proposals")
        .update(update_data)
        .eq("id", proposal_id)
        .eq("project_id", project_id)
        .execute()
    )
    if not response.data:
        raise RuntimeError("Creator review could not be saved.")
    return response.data[0]

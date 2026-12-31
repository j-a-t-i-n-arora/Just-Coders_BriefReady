
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export type AnalysisDomain = "Web" | "Mobile" | "Branding" | "Other";

export interface AnalysisRequest {
  project_name: string;
  original_request: string;
  additional_context?: string;
  domain: AnalysisDomain;
}

export interface CreateProjectResponse {
  message: string;
  project: {
    id: string;
    project_name: string;
    original_request: string;
    additional_context?: string | null;
    domain: AnalysisDomain;
  };
}

export interface Requirement {
  requirement: string;
  status: "Confirmed" | "Unclear" | "Missing";
  source_quote: string | null;
  reason: string;
  priority: "High" | "Medium" | "Low";
  confidence: number;
  clarification_question: string | null;
}

export interface SavedRequirementReview {
  requirement_category: "confirmed" | "unclear" | "missing";
  requirement_text: string;
  source_quote: string | null;
  reason: string;
  clarification_question: string | null;
  confidence: number;
  ai_status: "Confirmed" | "Unclear" | "Missing";
  ai_priority: "High" | "Medium" | "Low";
  reviewed_status: "Confirmed" | "Unclear" | "Missing";
  reviewed_priority: "High" | "Medium" | "Low";
  reviewer_note: string | null;
  is_reviewed: boolean;
  reviewed_at: string | null;
}

export interface SavedRequirementReviewsResponse {
  message: string;
  project_id: string;
  requirements: SavedRequirementReview[];
  total_requirements: number;
  reviewed_count: number;
  pending_count: number;
}

export interface ContradictionItem {
  type: "contradiction";
  requirement_a: string;
  requirement_b: string;
  source_quote_a?: string | null;
  source_quote_b?: string | null;
  explanation: string;
  clarification_question: string;
  priority: "High" | "Medium" | "Low";
  confidence: number;
}

export interface PotentialConflictItem {
  type: "trade_off";
  requirement_a: string;
  requirement_b: string;
  source_quote_a?: string | null;
  source_quote_b?: string | null;
  explanation: string;
  clarification_question: string;
  priority: "High" | "Medium" | "Low";
  confidence: number;
}

export interface RequirementCoverage {
  total_requirements: number;
  confirmed_count: number;
  unclear_count: number;
  missing_count: number;
  coverage_percentage: number;
}

export interface AnalysisResponse {
  project_summary: string;
  confirmed: Requirement[];
  unclear: Requirement[];
  missing: Requirement[];
  contradictions: ContradictionItem[];
  potential_conflicts: PotentialConflictItem[];
  coverage: RequirementCoverage;
}

export async function createProject(
  data: AnalysisRequest
): Promise<CreateProjectResponse> {
  const response = await fetch(`${API_BASE_URL}/projects`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(
      errorMessage || `Project creation failed (${response.status})`
    );
  }

  return response.json() as Promise<CreateProjectResponse>;
}

export async function analyseProject(
  data: AnalysisRequest
): Promise<AnalysisResponse> {
  const response = await fetch(`${API_BASE_URL}/projects/analyse`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(
      errorMessage || `Analysis failed (${response.status})`
    );
  }

  return response.json() as Promise<AnalysisResponse>;
}

export async function updateProjectAnalysis(
  projectId: string,
  analysis: AnalysisResponse
): Promise<string> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}/analysis`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(analysis),
    }
  );

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(
      errorMessage || `Analysis update failed (${response.status})`
    );
  }

  return response.json() as Promise<string>;
}

export interface ClientSessionResponse {
  message: string;
  session: {
    id: string;
    project_id: string;
    status: string;
    expires_at: string;
    created_at: string;
  };
  access_token: string;
  token_type: string;
}

export async function createClientSession(
  projectId: string,
  lifetimeDays: number
): Promise<ClientSessionResponse> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}/client-sessions`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        lifetime_days: lifetimeDays,
      }),
    }
  );

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(
      errorMessage || `Session creation failed (${response.status})`
    );
  }

  return response.json() as Promise<ClientSessionResponse>;
}

export async function revokeClientSession(
  projectId: string,
  sessionId: string
): Promise<string> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}/client-sessions/${sessionId}/revoke`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(
      errorMessage || `Session revocation failed (${response.status})`
    );
  }

  return response.json() as Promise<string>;
}

export interface ProjectListItem {
  id: string;
  project_name: string;
  domain: AnalysisDomain;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectsListResponse {
  message: string;
  total: number;
  projects: ProjectListItem[];
}

export async function fetchProjects(): Promise<ProjectsListResponse> {
  const response = await fetch(`${API_BASE_URL}/projects`);

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(
      errorMessage || `Unable to fetch projects (${response.status})`
    );
  }

  return response.json() as Promise<ProjectsListResponse>;
}

export async function fetchSavedRequirementReviews(
  projectId: string
): Promise<SavedRequirementReviewsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}/requirement-reviews`
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to fetch saved requirement reviews."
    );
  }

  return data as SavedRequirementReviewsResponse;
}

export function convertSavedReviewsToAnalysis(
  data: SavedRequirementReviewsResponse
): AnalysisResponse {
  const requirements: Requirement[] = data.requirements.map(item => ({
    requirement: item.requirement_text,

    status: item.is_reviewed
      ? item.reviewed_status
      : item.ai_status,

    source_quote: item.source_quote,
    reason: item.reason,

    priority: item.is_reviewed
      ? item.reviewed_priority
      : item.ai_priority,

    confidence: item.confidence,
    clarification_question: item.clarification_question
  }));

  const confirmed = requirements.filter(
    (item) => item.status === "Confirmed"
  );

  const unclear = requirements.filter(
    (item) => item.status === "Unclear"
  );

  const missing = requirements.filter(
    (item) => item.status === "Missing"
  );

  return {
    project_summary: "",
    confirmed,
    unclear,
    missing,
    contradictions: [],
    potential_conflicts: [],
    coverage: {
      total_requirements: requirements.length,
      confirmed_count: confirmed.length,
      unclear_count: unclear.length,
      missing_count: missing.length,
      coverage_percentage:
        requirements.length > 0
          ? Math.round((confirmed.length / requirements.length) * 100)
          : 0,
    },
  };
}

export interface ProjectDetailsResponse {
  message: string;
  project: {
    id: string;
    project_name: string;
    original_request: string;
    additional_context: string | null;
    domain: AnalysisDomain;
    status: string;
  };
}


export interface ProjectQuestion {
  id: string;
  project_id: string;
  question_id: string | null;
  priority: "High" | "Medium" | "Low";
  status: string;
  is_selected: boolean;
  source: string;
  custom_question_data: {
    reason: string;
    options: string[];
    category: string;
    answer_type: string;
    client_question: string;
    freelancer_question: string;
  } | null;
  question_bank: {
    reason: string;
    options: string[];
    category: string;
    answer_type: string;
    client_question: string;
    freelancer_question: string;
  } | null;
}

export interface ProjectQuestionsResponse {
  message: string;
  project_id: string;
  questions: ProjectQuestion[];
}

export async function fetchProjectQuestions(
  projectId: string
): Promise<ProjectQuestionsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}/questions`
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to fetch project questions."
    );
  }

  return data as ProjectQuestionsResponse;
}

export async function updateQuestionSelection(
  questionId: string,
  isSelected: boolean
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/project-questions/${questionId}/selection?is_selected=${isSelected}`,
    {
      method: "PATCH",
    }
  );

  if (!response.ok) {
    const data = await response.json();
    throw new Error(
      data.detail || "Unable to update question selection."
    );
  }
}


export async function fetchProjectDetails(
  projectId: string
): Promise<ProjectDetailsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}`
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to fetch project details."
    );
  }

  return data as ProjectDetailsResponse;
}

export async function analyseAndMatchProject(
  projectId: string
): Promise<AnalysisResponse> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}/analyse-and-match`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to analyse and generate questions."
    );
  }

  if (!data.analysis) {
    throw new Error("Analysis was not returned by the server.");
  }

  return data.analysis as AnalysisResponse;
}

export interface GenerateProjectBriefResponse {
  message: string;
  project_id: string;
  brief_id: string;
  version: number;
  approval_status: string;
  brief_content: Record<string, unknown>;
}

export async function generateProjectBrief(
  projectId: string
): Promise<GenerateProjectBriefResponse> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}/generate-brief`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to generate project brief."
    );
  }

  return data as GenerateProjectBriefResponse;
}


async function downloadProjectBrief(
  projectId: string,
  format: "pdf" | "docx"
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/projects/${projectId}/brief/export/${format}`
  );

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(
      data.detail || `Unable to download ${format.toUpperCase()} brief.`
    );
  }

  const blob = await response.blob();
  const fileUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = fileUrl;
  link.download = `BriefReady_Project_Brief.${format}`;
  document.body.appendChild(link);
  link.click();
  link.remove();

  URL.revokeObjectURL(fileUrl);
}

export async function downloadProjectBriefPDF(
  projectId: string
): Promise<void> {
  return downloadProjectBrief(projectId, "pdf");
}

export async function downloadProjectBriefDOCX(
  projectId: string
): Promise<void> {
  return downloadProjectBrief(projectId, "docx");
}

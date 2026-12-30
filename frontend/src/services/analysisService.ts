
const API_BASE_URL = "http://127.0.0.1:8000";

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

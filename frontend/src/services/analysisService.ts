
const API_BASE_URL = "http://127.0.0.1:8000";

export type AnalysisDomain = "Web" | "Mobile" | "Branding" | "Other";

export interface AnalysisRequest {
  project_name: string;
  original_request: string;
  additional_context?: string;
  domain: AnalysisDomain;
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

export interface AnalysisResponse {
  project_summary: string;
  confirmed: Requirement[];
  unclear: Requirement[];
  missing: Requirement[];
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

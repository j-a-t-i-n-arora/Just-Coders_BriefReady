

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export interface DiscoveryQuestion {
  id: string;
  project_id: string;
  question_id: string | null;
  priority: "High" | "Medium" | "Low";
  status: string;
  is_selected: boolean;
  source: string;
  question_bank: {
    category?: string;
    freelancer_question?: string;
    client_question?: string;
    reason?: string;
    answer_type?: string;
    options?: unknown[];
  };
}

interface DiscoveryQuestionsResponse {
  message: string;
  project_id: string;
  questions: DiscoveryQuestion[];
  total: number;
}

export interface ClientAnswerPayload {
  answer: string | string[];
  visual_feedback?: {
    sample_id: string;
    feedback: "like" | "dislike" | "partial";
    liked_elements?: string[];
    disliked_elements?: string[];
    explanation?: string | null;
  }[];
  rejected_all?: boolean;
  combination_instructions?: string | null;
  confirmed?: boolean;
}

export async function fetchClientDiscoveryQuestions(
  token: string
): Promise<DiscoveryQuestionsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/client-session/discovery-questions`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to load discovery questions."
    );
  }

  return data;
}

export async function submitClientDiscoveryAnswer(
  token: string,
  questionId: string,
  payload: ClientAnswerPayload
) {
  const response = await fetch(
    `${API_BASE_URL}/project-questions/${questionId}/answer`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(payload),
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to save your answer."
    );
  }

  return data;
}

export interface SavedClientResponse {
  client_answer_id: string;
  project_question_id: string;
  question_id: string | null;
  status: string;
  has_answer: boolean;
  answer: unknown;
  answer_data: {
    answer: string | string[];
    confirmed: boolean;
    rejected_all: boolean;
    visual_feedback: {
      sample_id: string;
      feedback: "like" | "dislike" | "partial";
      liked_elements: string[];
      disliked_elements: string[];
      explanation: string | null;
    }[];
    combination_instructions: string | null;
  };
  answered_at: string;
}

interface SavedClientResponsesResponse {
  message: string;
  project_id: string;
  responses: SavedClientResponse[];
  total: number;
  answered: number;
}

export async function fetchClientSavedResponses(
  token: string
): Promise<SavedClientResponsesResponse> {
  const response = await fetch(
    `${API_BASE_URL}/client-session/responses`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to load saved client responses."
    );
  }

  return data;
}
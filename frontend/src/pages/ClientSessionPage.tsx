
import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { fetchProjectQuestions } from "../services/analysisService";

interface Question {
  id: string;
  question: string;
  requirement: string;
  priority: "High" | "Medium" | "Low";
  isSelected: boolean;
}

export default function ClientSessionPage() {
  const location = useLocation();
  const navigate = useNavigate();

  const projectId =
    (location.state as { projectId?: string } | null)?.projectId ||
    new URLSearchParams(window.location.search).get("projectId") ||
    "";

  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadQuestions() {
      if (!projectId) {
        setError("Please open Client Session from a selected project.");
        setLoading(false);
        return;
      }

      try {
        const result = await fetchProjectQuestions(projectId);

        const selectedQuestions = result.questions
          .map((item: any) => {
            const details =
              item.custom_question_data ?? item.question_bank ?? {};

            return {
              id: item.id,
              question:
                details.client_question ||
                details.freelancer_question ||
                item.question ||
                "Project question",
              requirement: details.category || details.reason || "",
              priority: item.priority || "Medium",
              isSelected: item.is_selected,
            };
          })
          .filter((item: Question) => item.isSelected);

        setQuestions(selectedQuestions);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load project questions."
        );
      } finally {
        setLoading(false);
      }
    }

    loadQuestions();
  }, [projectId]);

  function updateAnswer(questionId: string, value: string) {
    setAnswers((previous) => ({
      ...previous,
      [questionId]: value,
    }));
  }

  return (
    <main className="client-session-page">
      <style>{`
        .client-session-page {
          max-width: 1100px;
          margin: 0 auto;
          padding: 38px 28px 60px;
          color: #263344;
        }

        .cs-eyebrow {
          font-size: 12px;
          font-weight: 700;
          letter-spacing: 1.2px;
          color: #7662d9;
          margin-bottom: 9px;
        }

        .cs-header h1 {
          font-size: 30px;
          margin: 0 0 9px;
        }

        .cs-header p {
          color: #7b8490;
          margin: 0;
          line-height: 1.6;
        }

        .cs-question-list {
          margin-top: 28px;
          display: flex;
          flex-direction: column;
          gap: 17px;
        }

        .cs-question-card {
          background: #fff;
          border: 1px solid #e6e8ec;
          border-radius: 12px;
          padding: 23px 25px;
        }

        .cs-question-top {
          display: flex;
          align-items: center;
          gap: 12px;
          margin-bottom: 15px;
        }

        .cs-number {
          width: 34px;
          height: 34px;
          display: grid;
          place-items: center;
          background: #f1f3f1;
          border-radius: 9px;
          font-size: 12px;
          font-weight: 700;
        }

        .cs-priority {
          font-size: 10px;
          font-weight: 800;
          padding: 6px 10px;
          border-radius: 6px;
          text-transform: uppercase;
        }

        .cs-high {
          color: #b94c39;
          background: #fff0eb;
        }

        .cs-medium {
          color: #96712a;
          background: #fff7df;
        }

        .cs-low {
          color: #46805a;
          background: #edf7ef;
        }

        .cs-question-card h3 {
          font-size: 15px;
          line-height: 1.6;
          margin: 0 0 7px;
        }

        .cs-requirement {
          color: #9299a2;
          font-size: 12px;
          margin: 0 0 19px;
        }

        .cs-answer-label {
          display: block;
          font-size: 12px;
          font-weight: 700;
          margin-bottom: 8px;
        }

        .cs-answer-input {
          width: 100%;
          min-height: 100px;
          box-sizing: border-box;
          resize: vertical;
          border: 1px solid #dfe2e8;
          border-radius: 9px;
          padding: 13px 14px;
          font: inherit;
          font-size: 13px;
          line-height: 1.6;
          outline: none;
          background: #fcfcfd;
        }

        .cs-answer-input:focus {
          border-color: #7662d9;
          box-shadow: 0 0 0 3px rgba(118, 98, 217, 0.1);
        }

        .cs-count {
          color: #9299a2;
          font-size: 11px;
          text-align: right;
          margin-top: 5px;
        }

        .cs-message {
          padding: 24px;
          border-radius: 10px;
          background: white;
          border: 1px solid #e6e8ec;
          color: #657080;
          margin-top: 25px;
        }

        .cs-footer {
          display: flex;
          justify-content: flex-end;
          margin-top: 28px;
          padding-top: 20px;
          border-top: 1px solid #e6e8ec;
        }

        .cs-continue-button {
          background: #7058d5;
          color: #fff;
          border: none;
          border-radius: 9px;
          padding: 14px 24px;
          font-size: 14px;
          font-weight: 700;
          cursor: pointer;
          transition: background 0.2s;
        }

        .cs-continue-button:hover {
          background: #5942bd;
        }

        .cs-continue-button:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        @media (max-width: 600px) {
          .client-session-page {
            padding: 25px 15px;
          }

          .cs-question-card {
            padding: 18px;
          }

          .cs-header h1 {
            font-size: 25px;
          }

          .cs-footer {
            justify-content: stretch;
          }

          .cs-continue-button {
            width: 100%;
          }
        }
      `}</style>

      <header className="cs-header">
        <div className="cs-eyebrow">BRIEFREADY WORKSPACE</div>
        <h1>Client Session</h1>
        <p>
          Record your client's responses to the selected priority
          questions during your discussion.
        </p>
      </header>

      {loading && (
        <div className="cs-message">
          Loading selected questions...
        </div>
      )}

      {!loading && error && (
        <div className="cs-message">{error}</div>
      )}

      {!loading && !error && questions.length === 0 && (
        <div className="cs-message">
          No questions selected for this project. Select questions
          from the Review Questions page first.
        </div>
      )}

      {!loading && !error && questions.length > 0 && (
        <>
          <section className="cs-question-list">
            {questions.map((item, index) => (
              <article className="cs-question-card" key={item.id}>
                <div className="cs-question-top">
                  <span className="cs-number">
                    {String(index + 1).padStart(2, "0")}
                  </span>

                  <span
                    className={`cs-priority cs-${item.priority.toLowerCase()}`}
                  >
                    {item.priority}
                  </span>
                </div>

                <h3>{item.question}</h3>

                {item.requirement && (
                  <p className="cs-requirement">
                    Related requirement: {item.requirement}
                  </p>
                )}

                <label
                  className="cs-answer-label"
                  htmlFor={`answer-${item.id}`}
                >
                  Client's response
                </label>

                <textarea
                  id={`answer-${item.id}`}
                  className="cs-answer-input"
                  placeholder="Enter the client's response here..."
                  value={answers[item.id] || ""}
                  onChange={(event) =>
                    updateAnswer(item.id, event.target.value)
                  }
                />

                <div className="cs-count">
                  {(answers[item.id] || "").length} characters
                </div>
              </article>
            ))}
          </section>

          <div className="cs-footer">
            <button
              type="button"
              className="cs-continue-button"
              onClick={() =>
                navigate("/brief", { state: { projectId } })
              }
              disabled={!projectId}
            >
              Save Responses & Continue to Brief →
            </button>
          </div>
        </>
      )}
    </main>
  );
}

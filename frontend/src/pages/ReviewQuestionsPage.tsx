
import {
    createClientSession,
    revokeClientSession,
    fetchProjectQuestions,
    updateQuestionSelection,
} from "../services/analysisService";
import { useLocation, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import {
    ArrowLeft,
    ArrowRight,
    Check,
    Clipboard,
    Copy,
    Eye,
    FileQuestion,
    Sparkles,
} from "lucide-react";
import type { AnalysisResponse } from "../services/analysisService";
import "./ReviewQuestionsPage.css";

interface ReviewProject {
    projectId: string;
    projectName: string;
    clientRequest: string;
    additionalContext: string;
    domain: string;
    analysis: AnalysisResponse;
}

interface ReviewQuestion {
    id: string;
    question: string;
    requirement: string;
    priority: "High" | "Medium" | "Low";
    isSelected: boolean;
}
export default function ReviewQuestionsPage() {
    const location = useLocation();
    const navigate = useNavigate();
    const project = location.state as ReviewProject | null;

    const [copied, setCopied] = useState(false);

    const [questions, setQuestions] = useState<ReviewQuestion[]>([]);
    const [selectedQuestions, setSelectedQuestions] = useState<number[]>([]);
    const [isLoadingQuestions, setIsLoadingQuestions] = useState(true);
    const [questionError, setQuestionError] = useState("");

    useEffect(() => {
        if (!project?.projectId) {
            setIsLoadingQuestions(false);
            return;
        }

        let isActive = true;

        const loadQuestions = async () => {
            try {
                setIsLoadingQuestions(true);
                setQuestionError("");

                const result = await fetchProjectQuestions(project.projectId);

                const mappedQuestions: ReviewQuestion[] =
                    result.questions.map((item) => {
                        const details =
                            item.custom_question_data ?? item.question_bank;

                        return {
                            id: item.id,
                            question:
                                details?.client_question ??
                                details?.freelancer_question ??
                                "Question details unavailable",
                            requirement:
                                details?.category ??
                                details?.reason ??
                                "Project requirement",
                            priority: item.priority,
                            isSelected: item.is_selected,
                        };
                    });

                if (isActive) {
                    setQuestions(mappedQuestions);

                    setSelectedQuestions(
                        mappedQuestions
                            .map((item, index) =>
                                item.isSelected ? index : -1
                            )
                            .filter((index) => index !== -1)
                    );
                }
            } catch (error) {
                if (isActive) {
                    setQuestionError(
                        error instanceof Error
                            ? error.message
                            : "Unable to load questions."
                    );
                }
            } finally {
                if (isActive) {
                    setIsLoadingQuestions(false);
                }
            }
        };

        loadQuestions();

        return () => {
            isActive = false;
        };
    }, [project?.projectId]);


    const [sessionModalOpen, setSessionModalOpen] = useState(false);

    const [sessionExpiry, setSessionExpiry] = useState(7);
    const [createdSession, setCreatedSession] = useState<{
        id: string;
        accessToken: string;
        expiresAt: string;
    } | null>(null);
    const [isCreatingSession, setIsCreatingSession] = useState(false);
    const [sessionError, setSessionError] = useState("");

    const [sessionLinkCopied, setSessionLinkCopied] = useState(false);

    
const toggleQuestion = async (index: number) => {
    const question = questions[index];
    if (!question) return;

    const isCurrentlySelected = selectedQuestions.includes(index);
    const newSelection = !isCurrentlySelected;

    try {
        setQuestionError("");

        await updateQuestionSelection(question.id, newSelection);

        setSelectedQuestions((previous) =>
            newSelection
                ? [...previous, index]
                : previous.filter((item) => item !== index)
        );

        console.log("Question selection saved:", question.id, newSelection);
    } catch (error) {
        setQuestionError(
            error instanceof Error
                ? error.message
                : "Unable to update question selection."
        );
    }
};

const clearSelection = async () => {
    try {
        setQuestionError("");

        const selectedIndexes = [...selectedQuestions];

        await Promise.all(
            selectedIndexes.map((index) =>
                updateQuestionSelection(questions[index].id, false)
            )
        );

        setSelectedQuestions([]);
        console.log("All questions deselected successfully.");
    } catch (error) {
        setQuestionError(
            error instanceof Error
                ? error.message
                : "Unable to clear question selection."
        );
    }
};

const selectAllQuestions = async () => {
    try {
        setQuestionError("");

        const unselectedQuestions = questions.filter(
            (_, index) => !selectedQuestions.includes(index)
        );

        await Promise.all(
            unselectedQuestions.map((question) =>
                updateQuestionSelection(question.id, true)
            )
        );

        setSelectedQuestions(questions.map((_, index) => index));
        console.log("All questions selected successfully.");
    } catch (error) {
        setQuestionError(
            error instanceof Error
                ? error.message
                : "Unable to select all questions."
        );
    }
};


    const handleCreateSession = async () => {
        if (!project?.projectId || selectedQuestions.length === 0) {
            setSessionError("Please select at least one question.");
            return;
        }

        setIsCreatingSession(true);
        setSessionError("");

        try {
            const result = await createClientSession(
                project.projectId,
                sessionExpiry
            );

            setCreatedSession({
                id: result.session.id,
                accessToken: result.access_token,
                expiresAt: result.session.expires_at,
            });
        } catch (error) {
            setSessionError(
                error instanceof Error
                    ? error.message
                    : "Unable to create private session."
            );
        } finally {
            setIsCreatingSession(false);
        }
    };

    const handleRevokeSession = async () => {
        if (!project?.projectId || !createdSession?.id) return;

        try {
            await revokeClientSession(project.projectId, createdSession.id);
            setCreatedSession(null);
            setSessionLinkCopied(false);
            setSessionError("");
        } catch (error) {
            setSessionError(
                error instanceof Error
                    ? error.message
                    : "Unable to revoke private session."
            );
        }
    };

    const clientSessionLink = createdSession
        ? `${window.location.origin}/client-session?token=${encodeURIComponent(
            createdSession.accessToken
        )}`
        : "";

    if (!project?.analysis) {
        return (
            <section className="review-empty">
                <h1>No questions available</h1>
                <p>Return to analysis and review a project first.</p>
                <button onClick={() => navigate("/analysis")}>
                    Back to analysis
                </button>
            </section>
        );
    }

    const copyQuestions = async () => {
        const selected = questions.filter((_, index) =>
            selectedQuestions.includes(index)
        );

        if (selected.length === 0) return;

        const text = selected
            .map(
                (item, index) =>
                    `${index + 1}. [${item.priority}] ${item.question}`
            )
            .join("\n\n");

        try {
            await navigator.clipboard.writeText(text);
            setCopied(true);
            window.setTimeout(() => setCopied(false), 2000);
        } catch {
            window.alert("Unable to copy questions. Please try again.");
        }
    };
    const highCount = questions.filter(
        (item) => item.priority === "High"
    ).length;

    const mediumCount = questions.filter(
        (item) => item.priority === "Medium"
    ).length;

    const lowCount = questions.filter(
        (item) => item.priority === "Low"
    ).length;

    return (
        <div className="review-questions-page">
            <button
                className="review-back-button"
                onClick={() => navigate("/analysis", { state: project })}
            >
                <ArrowLeft size={15} />
                Back to analysis
            </button>

            <header className="review-questions-header">
                <div>
                    <span className="eyebrow">STEP 3 · CLARIFICATION</span>
                    <h1>Review questions</h1>
                    <p>
                        Review the important questions before sharing them
                        with your client.
                    </p>
                </div>

                <div className="review-ai-label">
                    <Sparkles size={15} />
                    AI prioritised
                </div>
            </header>

            <section className="review-project-strip">
                <div>
                    <span>ACTIVE PROJECT</span>
                    <h2>{project.projectName}</h2>
                </div>
                <span className="review-domain">{project.domain}</span>
            </section>

            <section className="question-summary">
                <div>
                    <span>Total questions</span>
                    <strong>{questions.length}</strong>
                </div>
                <div>
                    <span>High priority</span>
                    <strong>{highCount}</strong>
                </div>
                <div>
                    <span>Medium priority</span>
                    <strong>{mediumCount}</strong>
                </div>
                <div>
                    <span>Low priority</span>
                    <strong>{lowCount}</strong>
                </div>
            </section>

            <section className="review-question-list">
                <div className="review-list-heading">
                    <div>
                        <h2>Questions for your client</h2>
                        <p>Start with the highest-priority questions.</p>
                    </div>
                    <div className="question-selection-info">
                        <span>
                            {selectedQuestions.length} of {questions.length} questions selected
                        </span>

                        {questions.length > 0 && (
                            selectedQuestions.length === questions.length ? (
                                <button
                                    type="button"
                                    onClick={clearSelection}
                                    className="clear-selection-button"
                                >
                                    Clear selection
                                </button>
                            ) : (
                                <button
                                    type="button"
                                    onClick={selectAllQuestions}
                                    className="clear-selection-button"
                                >
                                    Select all
                                </button>
                            )
                        )}
                    </div>
                    <button
                        className="copy-questions-button"
                        onClick={copyQuestions}
                        disabled={selectedQuestions.length === 0}
                    >
                        {copied ? <Check size={15} /> : <Copy size={15} />}
                        {copied ? "Copied" : "Copy all"}
                    </button>
                </div>

                {isLoadingQuestions ? (
                    <div className="review-no-questions">
                        <p>Loading questions...</p>
                    </div>
                ) : questionError ? (
                    <div className="review-no-questions">
                        <p>{questionError}</p>
                    </div>
                ) : questions.length === 0 ? (
                    <div className="review-no-questions">
                        <FileQuestion size={25} />
                        <h3>No clarification questions found</h3>
                        <p>
                            The current analysis does not contain any generated
                            clarification questions.
                        </p>
                    </div>
                ) : (
                    questions.map((item, index) => (
                        <article className="review-question-card" key={index}>
                            <input
                                type="checkbox"
                                className="review-question-checkbox"
                                checked={selectedQuestions.includes(index)}
                                onChange={() => toggleQuestion(index)}
                                aria-label={`Select question ${index + 1}`}
                            />

                            <div className="review-question-number">
                                {String(index + 1).padStart(2, "0")}
                            </div>
                            <div className="review-question-content">
                                <div className="review-question-top">
                                    <span
                                        className={`priority-tag priority-${item.priority.toLowerCase()}`}
                                    >
                                        {item.priority}
                                    </span>
                                </div>

                                <h3>{item.question}</h3>
                                <p>Related requirement: {item.requirement}</p>
                            </div>
                        </article>
                    ))
                )}
            </section>

            <section className="review-session-cta">
                <div className="review-session-icon">
                    <Clipboard size={21} />
                </div>

                <div>
                    <h2>Ready to clarify the scope?</h2>
                    <p>
                        Start a private client session to collect answers
                        and continue with Guided Discovery.
                    </p>
                </div>

                <button
                    onClick={() =>
                        navigate("/client-session", { state: project })
                    }
                >
                    Resolve with client
                    <ArrowRight size={16} />
                </button>

                <button
                    className="create-private-session-button"
                    onClick={() => setSessionModalOpen(true)}
                    disabled={selectedQuestions.length === 0}
                >
                    <Sparkles size={16} />
                    Create private session
                </button>

            </section>

            {sessionModalOpen && (
                <div
                    className="private-session-modal-overlay"
                    onClick={() => setSessionModalOpen(false)}
                >
                    <section
                        className="private-session-modal"
                        onClick={(event) => event.stopPropagation()}
                    >
                        <button
                            className="private-session-close"
                            onClick={() => setSessionModalOpen(false)}
                            aria-label="Close modal"
                        >
                            ×
                        </button>

                        <div className="private-session-modal-icon">
                            <Sparkles size={22} />
                        </div>

                        <span className="eyebrow">CLIENT COLLABORATION</span>
                        <h2>Create private session</h2>
                        <p>
                            Create a secure link to share selected clarification
                            questions with your client.
                        </p>

                        <div className="private-session-details">
                            <div>
                                <span>PROJECT</span>
                                <strong>{project.projectName}</strong>
                            </div>
                            <div>
                                <span>SELECTED QUESTIONS</span>
                                <strong>{selectedQuestions.length} questions</strong>
                            </div>
                            <div>
                                <span>SESSION ACCESS</span>
                                <strong>Private link · Client access</strong>
                            </div>
                        </div>

                        <div className="private-session-expiry">
                            <label htmlFor="session-expiry">Session link expiry</label>
                            <select
                                id="session-expiry"
                                value={sessionExpiry}
                                onChange={(event) =>
                                    setSessionExpiry(Number(event.target.value))
                                }
                            >
                                <option value={1}>1 day</option>
                                <option value={3}>3 days</option>
                                <option value={7}>7 days</option>
                                <option value={14}>14 days</option>
                                <option value={30}>30 days</option>
                            </select>
                        </div>

                        <div className="private-session-selected-list">
                            <h3>Questions included in session</h3>

                            {questions
                                .filter((_, index) => selectedQuestions.includes(index))
                                .map((item, index) => (
                                    <div className="private-session-question" key={index}>
                                        <span>{index + 1}.</span>
                                        <p>{item.question}</p>
                                        <small className={`priority-${item.priority.toLowerCase()}`}>
                                            {item.priority}
                                        </small>
                                    </div>
                                ))}
                        </div>

                        {createdSession ? (
                            <div className="private-session-notice">
                                <FileQuestion size={17} />
                                <span>Private session created. Share this link with your client:</span>

                                <input
                                    type="text"
                                    value={clientSessionLink}
                                    readOnly
                                    aria-label="Private client session link"
                                />

                                <button
                                    type="button"
                                    onClick={async () => {
                                        try {
                                            await navigator.clipboard.writeText(clientSessionLink);
                                            setSessionLinkCopied(true);
                                        } catch {
                                            setSessionError("Unable to copy link. Please copy it manually.");
                                        }
                                    }}
                                >
                                    {sessionLinkCopied ? "Copied!" : "Copy Link"}
                                </button>

                                <button
                                    type="button"
                                    className="private-session-revoke-button"
                                    onClick={handleRevokeSession}
                                >
                                    Revoke Session
                                </button>

                                <button
                                    type="button"
                                    className="private-session-preview-button"
                                    onClick={() => {
                                        navigate(
                                            `/guided-discovery?token=${encodeURIComponent(
                                                createdSession.accessToken
                                            )}`
                                        );
                                    }}
                                >
                                    <Eye size={16} />
                                    Preview as Client
                                </button>

                            </div>
                        ) : (
                            <div className="private-session-notice">
                                <FileQuestion size={17} />
                                <span>
                                    Create a secure private session to generate a shareable link.
                                </span>
                            </div>
                        )}

                        <button
                            className="private-session-done-button"
                            onClick={handleCreateSession}
                            disabled={isCreatingSession || !!createdSession}
                        >
                            {isCreatingSession
                                ? "Creating session..."
                                : createdSession
                                    ? "Session created"
                                    : "Create private link"}
                        </button>

                        {sessionError && (
                            <p className="session-error" role="alert">
                                {sessionError}
                            </p>
                        )}
                    </section>
                </div>
            )}
        </div>
    );
}

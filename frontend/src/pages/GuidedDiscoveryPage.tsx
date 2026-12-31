import "./GuidedDiscoveryPage.css";
import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
    fetchClientDiscoveryQuestions,
    submitClientDiscoveryAnswer,
    fetchClientSavedResponses,
    type DiscoveryQuestion,
} from "../services/guidedDiscoveryService";

import {
    fetchDesignSamples,
    normalizeVisualStyle,
    normalizeProjectCategory,
    FIXED_VISUAL_STYLES,
    type DesignSample,
} from "../services/designSampleService";

import { fetchProjectDetails } from "../services/analysisService";

export default function GuidedDiscoveryPage() {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const token = searchParams.get("token") || "";

    const [projectId, setProjectId] = useState("");

    const [questions, setQuestions] = useState<DiscoveryQuestion[]>([]);
    const [answers, setAnswers] = useState<Record<string, string | string[]>>({});
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [savingId, setSavingId] = useState("");

    const [showReview, setShowReview] = useState<
        "questions" | "review" | "finished"
    >("questions");

    const [designSamples, setDesignSamples] = useState<DesignSample[]>([]);
    const [selectedVisualStyle] = useState<string>(
        FIXED_VISUAL_STYLES[0]
    );
    const [visualLoading, setVisualLoading] = useState(false);
    const [visualError, setVisualError] = useState("");
    const [visualFeedback, setVisualFeedback] = useState<
        Record<string, "like" | "dislike" | "partial">
    >({});

    const [visualComments, setVisualComments] = useState<
        Record<string, string>
    >({});

    const [combinationInstructions, setCombinationInstructions] = useState("");
    const [rejectedAllDesigns, setRejectedAllDesigns] = useState(false);

    useEffect(() => {
        async function loadQuestions() {
            if (!token) {
                setError("Session token is missing.");
                setLoading(false);
                return;
            }

            try {
                const [questionResult, responseResult] = await Promise.all([
                    fetchClientDiscoveryQuestions(token),
                    fetchClientSavedResponses(token),
                ]);

                setProjectId(questionResult.project_id);

                setQuestions(questionResult.questions);

                const projectResult = await fetchProjectDetails(questionResult.project_id);
                console.log("Project name:", projectResult.project.project_name);
                console.log("Original request:", projectResult.project.original_request);
                console.log("Available project domain:", projectResult.project.domain);

                console.log("Current project details:", projectResult.project);

                setVisualLoading(true);
                setVisualError("");

                try {
                    const sampleResult = await fetchDesignSamples(projectResult.project.domain);

                    console.log(
                        "Available design categories:",
                        [...new Set(sampleResult.design_samples.map(sample => sample.project_category))]
                    );

                    const projectText = normalizeProjectCategory(
                        `${projectResult.project.project_name} ${projectResult.project.original_request}`
                    );

                    const availableCategories = [
                        ...new Set(
                            sampleResult.design_samples.map(
                                (sample) => sample.project_category
                            )
                        ),
                    ];

                    const matchedCategory = availableCategories
                        .filter((category) =>
                            projectText.includes(normalizeProjectCategory(category))
                        )
                        .sort((a, b) => b.length - a.length)[0];

                    if (!matchedCategory) {
                        throw new Error("Unable to identify a matching design category.");
                    }

                    const categorySamples = sampleResult.design_samples.filter(
                        (sample) =>
                            normalizeProjectCategory(sample.project_category) ===
                            normalizeProjectCategory(matchedCategory)
                    );

                    const uniqueStyles = new Map<string, DesignSample>();

                    categorySamples.forEach((sample) => {
                        const style = normalizeVisualStyle(
                            sample.design_data?.visual_style || sample.tagline
                        );

                        if (style && !uniqueStyles.has(style)) {
                            uniqueStyles.set(style, sample);
                        }
                    });

                    setDesignSamples(
                        FIXED_VISUAL_STYLES
                            .map((style) => uniqueStyles.get(style))
                            .filter((sample): sample is DesignSample => Boolean(sample))
                    );

                    console.log("Matched category:", matchedCategory);
                    console.log("Filtered design count:", uniqueStyles.size);
                } catch (err) {
                    setVisualError(
                        err instanceof Error
                            ? err.message
                            : "Unable to load design samples."
                    );
                } finally {
                    setVisualLoading(false);
                }

                const savedAnswers: Record<string, string | string[]> = {};

                responseResult.responses.forEach((response) => {
                    if (response.has_answer) {
                        const answer = response.answer_data?.answer;

                        if (typeof answer === "string" || Array.isArray(answer)) {
                            savedAnswers[response.project_question_id] = answer;
                        }
                    }
                });

                setAnswers(savedAnswers);
            } catch (err) {
                setError(
                    err instanceof Error
                        ? err.message
                        : "Unable to load discovery questions."
                );
            } finally {
                setLoading(false);
            }
        }

        loadQuestions();
    }, [token]);

    const updateAnswer = (
        questionId: string,
        value: string | string[]
    ) => {
        setAnswers((previous) => ({
            ...previous,
            [questionId]: value,
        }));
    };

    const handleSubmit = async (questionId: string) => {
        const answer = answers[questionId];

        if (
            answer === undefined ||
            answer === "" ||
            (Array.isArray(answer) && answer.length === 0)
        ) {
            setError("Please provide an answer before continuing.");
            return;
        }

        setSavingId(questionId);
        setError("");

        try {
            const selectedFeedback = designSamples
                .filter((sample) => visualFeedback[sample.id])
                .map((sample) => ({
                    sample_id: sample.id,
                    feedback: visualFeedback[sample.id],
                    liked_elements: [],
                    disliked_elements: [],
                    explanation: visualComments[sample.id] || null,
                }));
            await submitClientDiscoveryAnswer(token, questionId, {
                answer,
                confirmed: true,
                visual_feedback: selectedFeedback,
                rejected_all: rejectedAllDesigns,
                combination_instructions: combinationInstructions.trim() || null,
            });
        } catch (err) {
            setError(
                err instanceof Error ? err.message : "Unable to save answer."
            );
        } finally {
            setSavingId("");
        }
    };
    const filteredDesignSamples = designSamples.filter(
        (sample) =>
            normalizeVisualStyle(
                sample.design_data?.visual_style || sample.tagline
            ) === selectedVisualStyle
    );

    if (loading) {
        return <main className="guided-discovery-page">Loading questions...</main>;
    }

    if (error && questions.length === 0) {
        return (
            <main className="guided-discovery-page">
                <h1>Guided Discovery</h1>
                <p role="alert">{error}</p>
            </main>
        );
    }


    if (showReview === "finished") {
        return (
            <main className="guided-discovery-page discovery-finished">
                <div className="finished-card">
                    <div className="finished-icon">✓</div>

                    <p className="eyebrow">BRIEFREADY · DISCOVERY COMPLETE</p>

                    <h1>Thank you! You're all set.</h1>

                    <p>
                        Your answers and design preferences have been
                        reviewed. Your project brief can now be prepared
                        by your project team.
                    </p>

                    <button
                        type="button"
                        onClick={() =>
                            navigate("/brief", {
                                state: { projectId },
                            })
                        }
                    >
                        Go to Project Brief →
                    </button>
                </div>
            </main >
        );
    }



    if (showReview === "review") {
        return (
            <main className="guided-discovery-page">
                <p className="eyebrow">BRIEFREADY · CLIENT PREVIEW</p>

                <h1>Review your answers</h1>
                <p>
                    Please review your responses and visual preferences
                    before finishing discovery.
                </p>

                <section className="guided-question-card">
                    <h2>Project questions</h2>

                    {questions.map((item, index) => {
                        const question = item.question_bank;
                        const answer = answers[item.id];

                        return (
                            <div key={item.id} className="review-answer-item">
                                <span>QUESTION {index + 1}</span>

                                <h3>
                                    {question?.client_question || "Project question"}
                                </h3>

                                <p>
                                    {answer === undefined ||
                                        answer === "" ||
                                        (Array.isArray(answer) && answer.length === 0)
                                        ? "Not answered yet"
                                        : Array.isArray(answer)
                                            ? answer.join(", ")
                                            : answer}
                                </p>

                                <button
                                    type="button"
                                    onClick={() => setShowReview("questions")}
                                >
                                    Change answer
                                </button>
                            </div>
                        );
                    })}
                </section>


                <section className="guided-question-card">
                    <h2>Visual preferences</h2>

                    {designSamples
                        .filter((sample) => visualFeedback[sample.id])
                        .map((sample) => (
                            <div key={sample.id} className="review-answer-item">
                                <h3>{sample.name}</h3>
                                <p>
                                    Preference: {visualFeedback[sample.id]}
                                </p>
                                {visualComments[sample.id] && (
                                    <p>{visualComments[sample.id]}</p>
                                )}
                            </div>
                        ))}

                    {rejectedAllDesigns && (
                        <p>You rejected all suggested designs.</p>
                    )}

                    {combinationInstructions && (
                        <p>
                            Combination instructions: {combinationInstructions}
                        </p>
                    )}
                </section>

                <button
                    type="button"
                    onClick={() => setShowReview("questions")}
                >
                    ← Back to questions
                </button>

                <button
                    type="button"
                    onClick={() => setShowReview("finished")}
                >
                    Finish Discovery →
                </button>
            </main>
        );
    }


    return (
        <main className="guided-discovery-page">
            <p className="eyebrow">BRIEFREADY · CLIENT PREVIEW</p>
            <h1>Let's understand your preferences</h1>
            <p>
                Answer these project-specific questions so we can prepare a
                clearer project brief.
            </p>

            <p>{questions.length} questions for your project</p>


            <section className="visual-discovery-section">
                <h2>Choose your visual direction</h2>
                <p>
                    Pick one or mix ideas from several. You can also describe
                    what you want in your own words.
                </p>

                {visualLoading && <p>Loading design references...</p>}
                {visualError && <p role="alert">{visualError}</p>}

                {!visualLoading && !visualError && (
                    <p>{designSamples.length} design concepts</p>
                )}

                {!visualLoading && !visualError && (
                    <div className="visual-discovery-grid">
                        {designSamples.map((sample) => {
                            const styleName =
                                normalizeVisualStyle(
                                    sample.design_data?.visual_style || sample.tagline
                                )?.replace(/_/g, " ") || sample.name;

                            return (
                                <article
                                    className={`visual-sample-card ${visualFeedback[sample.id]
                                        ? "selected"
                                        : ""
                                        }`}
                                    key={sample.id}
                                >
                                    <img
                                        src={sample.preview_url}
                                        alt={`${styleName} design concept`}
                                        className="visual-sample-image"
                                        loading="lazy"
                                    />

                                    <div className="visual-sample-content">
                                        <div className="visual-sample-heading">
                                            <h3>{styleName}</h3>

                                            <span
                                                className={`visual-selection-indicator ${visualFeedback[sample.id]
                                                    ? "active"
                                                    : ""
                                                    }`}
                                            >
                                                {visualFeedback[sample.id] ? "✓" : ""}
                                            </span>
                                        </div>

                                        <p>{sample.description}</p>

                                        <p className="visual-concept-label">
                                            Illustrative concept, not a final design
                                        </p>

                                        <div className="visual-feedback-actions">
                                            {(["like", "partial", "dislike"] as const).map(
                                                (feedback) => (
                                                    <button
                                                        type="button"
                                                        key={feedback}
                                                        aria-pressed={
                                                            visualFeedback[sample.id] === feedback
                                                        }
                                                        className={
                                                            visualFeedback[sample.id] === feedback
                                                                ? "active"
                                                                : ""
                                                        }
                                                        onClick={() =>
                                                            setVisualFeedback((previous) => ({
                                                                ...previous,
                                                                [sample.id]: feedback,
                                                            }))
                                                        }
                                                    >
                                                        {feedback === "like"
                                                            ? "Like"
                                                            : feedback === "partial"
                                                                ? "Partially Like"
                                                                : "Dislike"}
                                                    </button>
                                                )
                                            )}
                                        </div>

                                        <textarea
                                            value={visualComments[sample.id] || ""}
                                            onChange={(event) =>
                                                setVisualComments((previous) => ({
                                                    ...previous,
                                                    [sample.id]: event.target.value,
                                                }))
                                            }
                                            placeholder="What do you like or dislike about this design?"
                                            rows={2}
                                        />
                                    </div>
                                </article>
                            );
                        })}
                    </div>
                )}
            </section>


            {!visualLoading && !visualError && (
                <div className="visual-discovery-grid">
                    {filteredDesignSamples.map((sample) => (
                        <article className="visual-sample-card" key={sample.id}>
                            <img
                                src={sample.preview_url}
                                alt={sample.name}
                                className="visual-sample-image"
                                loading="lazy"
                            />

                            <div className="visual-sample-content">
                                <h3>{sample.name}</h3>
                                <p>{sample.description}</p>

                                <div className="visual-feedback-actions">
                                    {(["like", "partial", "dislike"] as const).map((feedback) => (
                                        <button
                                            type="button"
                                            key={feedback}
                                            className={
                                                visualFeedback[sample.id] === feedback
                                                    ? "active"
                                                    : ""
                                            }
                                            onClick={() =>
                                                setVisualFeedback((previous) => ({
                                                    ...previous,
                                                    [sample.id]: feedback,
                                                }))
                                            }
                                        >
                                            {feedback === "like"
                                                ? "Like"
                                                : feedback === "partial"
                                                    ? "Partially like"
                                                    : "Dislike"}
                                        </button>
                                    ))}
                                </div>

                                <textarea
                                    value={visualComments[sample.id] || ""}
                                    onChange={(event) =>
                                        setVisualComments((previous) => ({
                                            ...previous,
                                            [sample.id]: event.target.value,
                                        }))
                                    }
                                    placeholder="What do you like or dislike about this design?"
                                    rows={2}
                                />
                            </div>
                        </article>
                    ))}
                </div>
            )}

            <section className="visual-combination-section">
                <h3>Combine your favourite designs</h3>
                <p>
                    Want to mix elements from different references? Tell us what
                    you would like to combine.
                </p>

                <textarea
                    value={combinationInstructions}
                    onChange={(event) =>
                        setCombinationInstructions(event.target.value)
                    }
                    placeholder="Example: I like the colours from design 1 and layout from design 2..."
                    rows={3}
                />

                <label>
                    <input
                        type="checkbox"
                        checked={rejectedAllDesigns}
                        onChange={(event) =>
                            setRejectedAllDesigns(event.target.checked)
                        }
                    />
                    None of these designs match my preference.
                </label>
            </section>

            {questions.length === 0 ? (
                <p>No selected discovery questions are available.</p>
            ) : (
                questions.map((item, index) => {
                    const question = item.question_bank;
                    const options = question?.options || [];
                    const answerType = question?.answer_type || "text";
                    const currentAnswer = answers[item.id] ?? "";

                    return (
                        <section className="guided-question-card" key={item.id}>
                            <span>QUESTION {index + 1}</span>
                            <h2>{question?.client_question || "Project question"}</h2>

                            {question?.reason && <p>{question.reason}</p>}

                            {options.length > 0 ? (
                                <div className="guided-question-options">
                                    {options.map((option, optionIndex) => {
                                        const optionValue =
                                            typeof option === "string"
                                                ? option
                                                : String(
                                                    (option as { label?: string; value?: string }).label ||
                                                    (option as { value?: string }).value ||
                                                    `Option ${optionIndex + 1}`
                                                );

                                        if (
                                            answerType.toLowerCase().includes("multi") ||
                                            answerType.toLowerCase().includes("multiple")
                                        ) {
                                            const selected = Array.isArray(currentAnswer)
                                                ? currentAnswer
                                                : [];

                                            return (
                                                <label key={optionIndex}>
                                                    <input
                                                        type="checkbox"
                                                        checked={selected.includes(optionValue)}
                                                        onChange={(event) => {
                                                            const next = event.target.checked
                                                                ? [...selected, optionValue]
                                                                : selected.filter((value) => value !== optionValue);

                                                            updateAnswer(item.id, next);
                                                        }}
                                                    />
                                                    {optionValue}
                                                </label>
                                            );
                                        }

                                        return (
                                            <label key={optionIndex}>
                                                <input
                                                    type="radio"
                                                    name={`question-${item.id}`}
                                                    checked={currentAnswer === optionValue}
                                                    onChange={() => updateAnswer(item.id, optionValue)}
                                                />
                                                {optionValue}
                                            </label>
                                        );
                                    })}
                                </div>
                            ) : (
                                <textarea
                                    value={typeof currentAnswer === "string" ? currentAnswer : ""}
                                    onChange={(event) =>
                                        updateAnswer(item.id, event.target.value)
                                    }
                                    placeholder="Write your answer..."
                                    rows={3}
                                />
                            )}

                            <button
                                type="button"
                                onClick={() => handleSubmit(item.id)}
                                disabled={savingId === item.id}
                            >
                                {savingId === item.id ? "Saving..." : "Save answer"}
                            </button>
                        </section>
                    );
                })
            )}
            <div className="guided-review-action">
                <button
                    type="button"
                    onClick={() => setShowReview("review")}
                >
                    Review answers →
                </button>
            </div>

            {error && <p role="alert">{error}</p>}
        </main>
    );
}

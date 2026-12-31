
import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  ArrowLeft,
  BarChart3,
  CheckCircle2,
  CircleAlert,
  CircleHelp,
  FileText,
  Pencil,
  Sparkles,
} from "lucide-react";
import {
  updateProjectAnalysis,
  fetchSavedRequirementReviews,
  convertSavedReviewsToAnalysis,
  type AnalysisResponse,
  type Requirement,
} from "../services/analysisService";
import "./AnalysisPage.css";

interface AnalysisPageState {
  projectId: string;
  projectName: string;
  clientRequest: string;
  additionalContext: string;
  domain: string;
  analysis: AnalysisResponse;
}

type StatusFilter = "Confirmed" | "Unclear" | "Missing";




function renderHighlightedRequest(
  source: string,
  analysis: AnalysisResponse,
  selectedRequirement: string | null,
  onSelectRequirement: (quote: string) => void
) {
  const requirements = [
    ...analysis.confirmed,
    ...analysis.unclear,
    ...analysis.missing,
  ];

  const quoteStatuses = new Map<string, string>();

  requirements.forEach((item) => {
    if (item.source_quote?.trim()) {
      quoteStatuses.set(
        item.source_quote.toLowerCase(),
        item.status.toLowerCase()
      );
    }
  });

  // Add both source statements from every contradiction
  analysis.contradictions.forEach((item) => {
    [item.source_quote_a, item.source_quote_b].forEach((quote) => {
      if (quote?.trim()) {
        quoteStatuses.set(
          quote.toLowerCase(),
          "contradiction"
        );
      }
    });
  });

  const quotes = [...quoteStatuses.keys()].sort(
    (a, b) => b.length - a.length
  );

  if (quotes.length === 0) return source;

  const escapedQuotes = quotes.map((quote) =>
    quote.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
  );

  const pattern = new RegExp(
    `(${escapedQuotes.join("|")})`,
    "gi"
  );

  return source.split(pattern).map((part, index) => {
    const status = quoteStatuses.get(part.toLowerCase());

    if (!status) return part;

    const isSelected =
      selectedRequirement?.toLowerCase() === part.toLowerCase();

    return (
      <mark
        key={index}
        className={`source-highlight source-highlight-${status} ${isSelected ? "source-highlight-selected" : ""
          }`}
        role="button"
        tabIndex={0}
        onClick={() => {
          onSelectRequirement(part);

          requestAnimationFrame(() => {
            document
              .querySelector(".source-highlight-selected")
              ?.scrollIntoView({
                behavior: "smooth",
                block: "center",
              });
          });
        }}
      >
        {part}
      </mark>
    );
  });
}



export default function AnalysisPage() {
  const location = useLocation();
  const project = location.state as AnalysisPageState | null;
  const projectId = project?.projectId;
  const [savedAnalysis, setSavedAnalysis] =
    useState<AnalysisResponse | null>(project?.analysis ?? null);

  const [currentAnalysis, setCurrentAnalysis] =
    useState<AnalysisResponse | null>(project?.analysis ?? null);

  const [isLoadingSavedAnalysis, setIsLoadingSavedAnalysis] = useState(false);
  const [savedAnalysisError, setSavedAnalysisError] = useState("");

  const sourcePanelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!projectId || savedAnalysis) return;

    let isActive = true;

    setIsLoadingSavedAnalysis(true);
    setSavedAnalysisError("");

    fetchSavedRequirementReviews(projectId)
      .then((result) => {
        if (isActive) {
          const convertedAnalysis = convertSavedReviewsToAnalysis(result);
          setSavedAnalysis(convertedAnalysis);
          setCurrentAnalysis(convertedAnalysis);
        }
      })
      .catch((error) => {
        if (isActive) {
          setSavedAnalysisError(
            error instanceof Error
              ? error.message
              : "Unable to load saved analysis."
          );
        }
      })
      .finally(() => {
        if (isActive) setIsLoadingSavedAnalysis(false);
      });

    return () => {
      isActive = false;
    };
  }, [projectId, savedAnalysis]);

  const [activeFilter, setActiveFilter] =
    useState<StatusFilter>("Confirmed");

  const [selectedRequirement, setSelectedRequirement] =
    useState<string | null>(null);
  const [editingRequirement, setEditingRequirement] =
    useState<Requirement | null>(null);

  const [editedRequirements, setEditedRequirements] =
    useState<string[]>([]);

  const [editForm, setEditForm] = useState({
    requirement: "",
    status: "Confirmed" as StatusFilter,
    reason: "",
    priority: "Medium" as Requirement["priority"],
    clarification_question: "",
  });

  const hasUnsavedChanges = editingRequirement
    ? editForm.requirement !== editingRequirement.requirement ||
    editForm.status !== editingRequirement.status ||
    editForm.reason !== editingRequirement.reason ||
    editForm.priority !== editingRequirement.priority ||
    editForm.clarification_question !==
    (editingRequirement.clarification_question ?? "")
    : false;
  const [selectedDomain, setSelectedDomain] =
    useState(project?.domain ?? "Web");

  const [priorityFilter, setPriorityFilter] =
    useState<"All" | "High" | "Medium" | "Low">("All");

  if (isLoadingSavedAnalysis) {
    return (
      <section className="analysis-empty">
        <h1>Loading project analysis...</h1>
      </section>
    );
  }

  if (!project || savedAnalysisError || !savedAnalysis || !currentAnalysis) {
    return (
      <section className="analysis-empty">
        <h1>{savedAnalysisError ? "Unable to load analysis" : "No analysis available"}</h1>
        <p>
          {savedAnalysisError ||
            "Start a new project to analyse a client request."}
        </p>
        <Link to="/projects">Back to projects</Link>
      </section>
    );
  }

  const confirmedCount = currentAnalysis.confirmed.length;
  const unclearCount = currentAnalysis.unclear.length;
  const missingCount = currentAnalysis.missing.length;

  const totalRequirements =
    confirmedCount + unclearCount + missingCount;

  const coverage =
    totalRequirements === 0
      ? 0
      : Math.round((confirmedCount / totalRequirements) * 100);

  const findings: Record<StatusFilter, Requirement[]> = {
    Confirmed: currentAnalysis.confirmed,
    Unclear: currentAnalysis.unclear,
    Missing: currentAnalysis.missing,
  };

  const activeFindings = findings[activeFilter];


  const filteredFindings = activeFindings.filter(
    (item) =>
      priorityFilter === "All" || item.priority === priorityFilter
  );

  const statusIcons = {
    Confirmed: CheckCircle2,
    Unclear: CircleHelp,
    Missing: CircleAlert,
  };

  const StatusIcon = statusIcons[activeFilter];

  return (
    <div className="analysis-page">
      <Link to="/new-project" className="back-link">
        <ArrowLeft size={15} />
        Back to project intake
      </Link>


      <header className="analysis-page-header">
        <div>
          <p className="eyebrow">STEP 2 · REVIEW</p>
          <h1>Request analysis</h1>
          <p>
            Review what the client said, spot contradictions,
            and confirm the project domain.
          </p>
        </div>

        <span className="analysis-status">
          <span />
          Analysis complete
        </span>
      </header>

      <div className="analysis-project-heading">
        <div className="active-project-details">
          <span>ACTIVE PROJECT</span>
          <h2>{project.projectName}</h2>
        </div>

        <div className="active-project-actions">
          <div className="domain-chip">
            <Sparkles size={14} />
            {selectedDomain}
          </div>

          <Link
            to="/review-questions"
            state={{
              projectId: project.projectId,
              projectName: project.projectName,
              clientRequest: project.clientRequest,
              additionalContext: project.additionalContext,
              domain: selectedDomain,
              analysis: currentAnalysis,
            }}
            className="review-questions-button"
          >
            <FileText size={16} />
            Review Questions
          </Link>
        </div>
      </div>


      <div className="analysis-workspace-grid">
        <aside className="analysis-source-column">
          <section className="source-panel">

            <div className="workspace-panel-heading">
              <div className="panel-icon">
                <FileText size={17} />
              </div>

              <div>
                <h2>Original client request</h2>
                <p>Unchanged source text from the client.</p>
              </div>
            </div>


            <div className="source-text" ref={sourcePanelRef}>
              {renderHighlightedRequest(
                project.clientRequest,
                currentAnalysis,
                selectedRequirement,
                (quote) => {
                  setSelectedRequirement(quote);

                  if (currentAnalysis.confirmed.some(
                    (item) => item.source_quote?.toLowerCase() === quote.toLowerCase()
                  )) {
                    setActiveFilter("Confirmed");
                  } else if (currentAnalysis.unclear.some(
                    (item) => item.source_quote?.toLowerCase() === quote.toLowerCase()
                  )) {
                    setActiveFilter("Unclear");
                  } else if (currentAnalysis.missing.some(
                    (item) => item.source_quote?.toLowerCase() === quote.toLowerCase()
                  )) {
                    setActiveFilter("Missing");
                  }
                }
              )}
            </div>

            {project.additionalContext && (
              <div className="additional-context">
                <strong>Additional context</strong>
                <p>{project.additionalContext}</p>
              </div>
            )}

            <div className="source-legend">
              <span><i className="legend-confirmed" /> Confirmed</span>
              <span><i className="legend-unclear" /> Unclear</span>
              <span><i className="legend-contradiction" /> Contradiction</span>
            </div>
          </section>

          <section className="coverage-panel">
            <div className="coverage-panel-heading">
              <BarChart3 size={17} />
              <strong>Coverage aid, not a quality score</strong>
            </div>

            <div className="coverage-track">
              <div
                className="coverage-fill"
                style={{ width: `${coverage}%` }}
              />
            </div>

            <p>
              {confirmedCount} of {totalRequirements} identified findings
              are confirmed.
            </p>
          </section>
          <section className="domain-selector-panel">
            <div className="domain-selector-heading">
              <div>
                <h3>Project domain</h3>
                <p>Choose the domain that best matches this request.</p>
              </div>
              <span>REVIEW</span>
            </div>

            <div className="domain-options">
              {(["Web", "Mobile", "Branding"] as const).map((domain) => (
                <button
                  key={domain}
                  type="button"
                  aria-pressed={selectedDomain === domain}
                  className={`domain-option ${selectedDomain === domain ? "domain-option-active" : ""
                    }`}
                  onClick={() => setSelectedDomain(domain)}
                >
                  {domain}
                  {selectedDomain === domain && <CheckCircle2 size={14} />}
                </button>
              ))}
            </div>

            <p className="domain-selector-note">
              Changing the domain here updates your review selection. It does not
              rerun AI analysis.
            </p>
          </section>
        </aside>

        <section className="findings-panel">
          <div className="workspace-panel-heading">
            <div className="panel-icon">
              <BarChart3 size={17} />
            </div>
            <div>
              <h2>AI findings</h2>
              <p>Select a finding to review its source and explanation.</p>
            </div>
          </div>

          <div className="findings-tabs" role="tablist" aria-label="Finding status">
            <button
              type="button"
              role="tab"
              aria-selected={activeFilter === "Confirmed"}
              className={activeFilter === "Confirmed" ? "active" : ""}
              onClick={() => setActiveFilter("Confirmed")}
            >
              Confirmed <span>{confirmedCount}</span>
            </button>

            <button
              type="button"
              role="tab"
              aria-selected={activeFilter === "Unclear"}
              className={activeFilter === "Unclear" ? "active" : ""}
              onClick={() => setActiveFilter("Unclear")}
            >
              Unclear <span>{unclearCount}</span>
            </button>

            <button
              type="button"
              role="tab"
              aria-selected={activeFilter === "Missing"}
              className={activeFilter === "Missing" ? "active" : ""}
              onClick={() => setActiveFilter("Missing")}
            >
              Missing <span>{missingCount}</span>
            </button>
          </div>

          <div className="priority-filter-row">
            <span>Filter by priority</span>

            <select
              value={priorityFilter}
              onChange={(event) =>
                setPriorityFilter(
                  event.target.value as "All" | "High" | "Medium" | "Low"
                )
              }
              aria-label="Filter findings by priority"
            >
              <option value="All">All priorities</option>
              <option value="High">High priority</option>
              <option value="Medium">Medium priority</option>
              <option value="Low">Low priority</option>
            </select>
          </div>
          <div className="findings-list" role="tabpanel">
            {filteredFindings.length === 0 ? (
              <div className="findings-empty">
                <StatusIcon size={25} />
                <h3>No {activeFilter.toLowerCase()} findings</h3>
                <p>There are no findings in this category.</p>
              </div>
            ) :
              (
                filteredFindings.map((item, index) => (
                  <article
                    className={`finding-card finding-${activeFilter.toLowerCase()} ${selectedRequirement?.toLowerCase() === item.source_quote?.toLowerCase()
                      ? "finding-card-selected"
                      : ""
                      }`}
                    key={`${item.requirement}-${index}`}
                    onClick={() => {
                      if (item.source_quote) {
                        setSelectedRequirement(item.source_quote);

                        requestAnimationFrame(() => {
                          document
                            .querySelector(".source-highlight-selected")
                            ?.scrollIntoView({
                              behavior: "smooth",
                              block: "center",
                            });
                        });
                      }
                    }}
                  >
                    <div className="finding-card-heading">
                      <div className="finding-title">
                        <span className="finding-status-icon">
                          <StatusIcon size={15} />
                        </span>
                        <div>
                          <span className="finding-category">
                            {item.status} requirement
                          </span>
                          <h3>{item.requirement}</h3>
                          {editedRequirements.includes(
                            item.source_quote || item.requirement
                          ) && (
                              <span className="creator-edited-badge">
                                <Pencil size={11} />
                                Creator edited
                              </span>
                            )}
                        </div>
                      </div>

                      <div className="finding-card-actions">
                        <span className={`priority-tag priority-${item.priority.toLowerCase()}`}>
                          {item.priority}
                        </span>

                        <button
                          type="button"
                          className="edit-finding-button"
                          onClick={(event) => {
                            event.stopPropagation();

                            setEditingRequirement(item);
                            setEditForm({
                              requirement: item.requirement,
                              status: item.status,
                              reason: item.reason,
                              priority: item.priority,
                              clarification_question: item.clarification_question ?? "",
                            });
                          }}
                        >
                          <Pencil size={13} />
                          Edit
                        </button>
                      </div>
                    </div>

                    <p className="finding-reason">{item.reason}</p>

                    {item.source_quote && (
                      <div className="finding-evidence">
                        <span className="evidence-label">
                          <FileText size={12} />
                          SOURCE EVIDENCE
                        </span>
                        <p>“{item.source_quote}”</p>
                      </div>
                    )}

                    <div className="finding-footer">
                      <span className="finding-status-label">
                        <StatusIcon size={12} />
                        {item.status}
                      </span>
                      <span className="confidence-label">
                        {Math.round(item.confidence * 100)}% AI confidence
                      </span>
                    </div>

                    {item.clarification_question && (
                      <div className="finding-question">
                        <strong>
                          <CircleHelp size={13} />
                          Clarification needed
                        </strong>
                        <p>{item.clarification_question}</p>
                      </div>
                    )}
                  </article>
                ))
              )}
          </div>
          {currentAnalysis.contradictions?.length > 0 && (
            <section className="contradictions-section">
              <div className="contradictions-heading">
                <div>
                  <span className="eyebrow">NEEDS ATTENTION</span>
                  <h3>Conflicting requirements</h3>
                  <p>
                    These statements may conflict and need clarification
                    before the project scope is finalised.
                  </p>
                </div>

                <span className="contradiction-count">
                  {currentAnalysis.contradictions.length} found
                </span>
              </div>

              {currentAnalysis.contradictions.map((item, index) => (
                <article
                  className="contradiction-card"
                  key={`${item.requirement_a}-${index}`}
                >
                  <div className="contradiction-card-top">
                    <CircleAlert size={17} />
                    <strong>Potential contradiction</strong>

                    <span
                      className={`priority-tag priority-${item.priority.toLowerCase()}`}
                    >
                      {item.priority}
                    </span>
                  </div>

                  <div className="contradiction-statements">
                    <div>
                      <span>STATEMENT A</span>
                      <p>{item.requirement_a}</p>
                      {item.source_quote_a && (
                        <blockquote>“{item.source_quote_a}”</blockquote>
                      )}
                    </div>

                    <div>
                      <span>STATEMENT B</span>
                      <p>{item.requirement_b}</p>
                      {item.source_quote_b && (
                        <blockquote>“{item.source_quote_b}”</blockquote>
                      )}
                    </div>
                  </div>

                  <div className="contradiction-explanation">
                    <strong>Why this may conflict</strong>
                    <p>{item.explanation}</p>
                  </div>

                  <div className="contradiction-question">
                    <CircleHelp size={14} />
                    <div>
                      <strong>Clarification question</strong>
                      <p>{item.clarification_question}</p>
                    </div>
                  </div>
                </article>
              ))}
            </section>
          )}

          {currentAnalysis.potential_conflicts?.length > 0 && (
            <section className="potential-conflicts-section">
              <div className="contradictions-heading">
                <div>
                  <span className="eyebrow">DECISIONS TO REVIEW</span>
                  <h3>Potential trade-offs</h3>
                  <p>
                    These requirements may involve compromises.
                    Review the impact before finalising the scope.
                  </p>
                </div>

                <span className="trade-off-count">
                  {currentAnalysis.potential_conflicts.length} found
                </span>
              </div>

              {currentAnalysis.potential_conflicts.map((item, index) => (
                <article
                  className="trade-off-card"
                  key={`${item.requirement_a}-${index}`}
                >
                  <div className="contradiction-card-top">
                    <Sparkles size={16} />
                    <strong>Potential trade-off</strong>
                    <span
                      className={`priority-tag priority-${item.priority.toLowerCase()}`}
                    >
                      {item.priority}
                    </span>
                  </div>

                  <div className="trade-off-requirements">
                    <div>
                      <span>REQUIREMENT A</span>
                      <p>{item.requirement_a}</p>
                    </div>

                    <div>
                      <span>REQUIREMENT B</span>
                      <p>{item.requirement_b}</p>
                    </div>
                  </div>

                  <div className="contradiction-explanation">
                    <strong>Possible trade-off</strong>
                    <p>{item.explanation}</p>
                  </div>

                  <div className="contradiction-question">
                    <CircleHelp size={14} />
                    <div>
                      <strong>Question to resolve</strong>
                      <p>{item.clarification_question}</p>
                    </div>
                  </div>
                </article>
              ))}
            </section>
          )}
        </section>
      </div>

      {editingRequirement && (
        <div
          className="edit-modal-overlay"
          onClick={() => {
            if (!editingRequirement) return;

            const updatedRequirement: Requirement = {
              ...editingRequirement,
              requirement: editForm.requirement.trim(),
              status: editForm.status,
              reason: editForm.reason.trim(),
              priority: editForm.priority,
              clarification_question:
                editForm.clarification_question.trim() || null,
            };

            setCurrentAnalysis((previous) => {
              if (!previous) return previous;

              return {
                ...previous,
                confirmed: previous.confirmed.filter(
                  (item) => item !== editingRequirement
                ),
                unclear: previous.unclear.filter(
                  (item) => item !== editingRequirement
                ),
                missing: previous.missing.filter(
                  (item) => item !== editingRequirement
                ),
                [editForm.status.toLowerCase()]: [
                  ...previous[
                  editForm.status.toLowerCase() as keyof Pick<
                    AnalysisResponse,
                    "confirmed" | "unclear" | "missing"
                  >
                  ],
                  updatedRequirement,
                ],
              };
            });

            setActiveFilter(editForm.status);
            setSelectedRequirement(editingRequirement.source_quote);
            setEditingRequirement(null);
          }}
        >
          <section
            className="edit-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="edit-modal-title"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="edit-modal-header">
              <div>
                <span className="eyebrow">REVIEW FINDING</span>
                <h2 id="edit-modal-title">Edit requirement</h2>
                <p>Correct the AI interpretation before saving.</p>
              </div>

              <button
                type="button"
                className="edit-modal-close"
                onClick={() => {
                  if (hasUnsavedChanges) {
                    const shouldDiscard = window.confirm(
                      "You have unsaved changes. Are you sure you want to discard them?"
                    );

                    if (!shouldDiscard) return;
                  }

                  setEditingRequirement(null);
                }}
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>

            <div className="edit-modal-body">
              <label>
                Requirement
                <input
                  value={editForm.requirement}
                  onChange={(event) =>
                    setEditForm({
                      ...editForm,
                      requirement: event.target.value,
                    })
                  }
                />
              </label>

              <label>
                Classification
                <select
                  value={editForm.status}
                  onChange={(event) =>
                    setEditForm({
                      ...editForm,
                      status: event.target.value as StatusFilter,
                    })
                  }
                >
                  <option value="Confirmed">Confirmed</option>
                  <option value="Unclear">Unclear</option>
                  <option value="Missing">Missing</option>
                </select>
              </label>

              <label>
                Explanation
                <textarea
                  rows={3}
                  value={editForm.reason}
                  onChange={(event) =>
                    setEditForm({
                      ...editForm,
                      reason: event.target.value,
                    })
                  }
                />
              </label>

              <div className="edit-evidence-note">
                <FileText size={15} />
                <div>
                  <strong>Original source evidence</strong>
                  <p>
                    {editingRequirement.source_quote ||
                      "No direct source evidence. This requirement was identified as missing."}
                  </p>
                  <span>Source evidence is read-only.</span>
                </div>
              </div>

              <label>
                Priority
                <select
                  value={editForm.priority}
                  onChange={(event) =>
                    setEditForm({
                      ...editForm,
                      priority: event.target.value as Requirement["priority"],
                    })
                  }
                >
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </label>

              <label>
                Clarification question
                <textarea
                  rows={2}
                  value={editForm.clarification_question}
                  onChange={(event) =>
                    setEditForm({
                      ...editForm,
                      clarification_question: event.target.value,
                    })
                  }
                  placeholder="Add a question if clarification is needed..."
                />
              </label>
            </div>

            <div className="edit-modal-footer">
              <button
                type="button"
                className="edit-cancel-button"
                onClick={() => {
                  if (hasUnsavedChanges) {
                    const shouldDiscard = window.confirm(
                      "You have unsaved changes. Are you sure you want to discard them?"
                    );

                    if (!shouldDiscard) return;
                  }

                  setEditingRequirement(null);
                }}
              >
                Cancel
              </button>

              <button
                type="button"
                className="edit-save-button"
                disabled={
                  !editForm.requirement.trim() ||
                  !editForm.reason.trim()
                }
                onClick={async () => {
                  if (!editingRequirement) return;

                  const updatedRequirement: Requirement = {
                    ...editingRequirement,
                    requirement: editForm.requirement.trim(),
                    status: editForm.status,
                    reason: editForm.reason.trim(),
                    priority: editForm.priority,
                    clarification_question:
                      editForm.clarification_question.trim() || null,
                  };

                  const confirmed = currentAnalysis.confirmed.filter(
                    (item) => item !== editingRequirement
                  );

                  const unclear = currentAnalysis.unclear.filter(
                    (item) => item !== editingRequirement
                  );

                  const missing = currentAnalysis.missing.filter(
                    (item) => item !== editingRequirement
                  );

                  const nextConfirmed =
                    editForm.status === "Confirmed"
                      ? [...confirmed, updatedRequirement]
                      : confirmed;

                  const nextUnclear =
                    editForm.status === "Unclear"
                      ? [...unclear, updatedRequirement]
                      : unclear;

                  const nextMissing =
                    editForm.status === "Missing"
                      ? [...missing, updatedRequirement]
                      : missing;

                  const totalRequirements =
                    nextConfirmed.length + nextUnclear.length + nextMissing.length;

                  const updatedAnalysis: AnalysisResponse = {
                    ...currentAnalysis,
                    confirmed: nextConfirmed,
                    unclear: nextUnclear,
                    missing: nextMissing,
                    coverage: {
                      total_requirements: totalRequirements,
                      confirmed_count: nextConfirmed.length,
                      unclear_count: nextUnclear.length,
                      missing_count: nextMissing.length,
                      coverage_percentage:
                        totalRequirements > 0
                          ? Math.round((nextConfirmed.length / totalRequirements) * 100)
                          : 0,
                    },
                  };

                  try {
                    await updateProjectAnalysis(project.projectId, updatedAnalysis);

                    setCurrentAnalysis(updatedAnalysis);

                    setEditedRequirements((previous) => {
                      const key =
                        editingRequirement.source_quote ||
                        editingRequirement.requirement;

                      return previous.includes(key)
                        ? previous
                        : [...previous, key];
                    });

                    setActiveFilter(editForm.status);
                    setSelectedRequirement(editingRequirement.source_quote);
                    setEditingRequirement(null);
                  } catch (error) {
                    window.alert(
                      error instanceof Error
                        ? error.message
                        : "Unable to save analysis changes."
                    );
                  }
                }}
              >
                Save changes
              </button>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

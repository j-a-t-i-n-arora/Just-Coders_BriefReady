
import { useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  ArrowLeft,
  BarChart3,
  CheckCircle2,
  CircleAlert,
  CircleHelp,
  FileText,
  Sparkles,
} from "lucide-react";
import type { AnalysisResponse, Requirement } from "../services/analysisService";
import "./AnalysisPage.css";

interface AnalysisPageState {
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
  className={`source-highlight source-highlight-${status} ${
    isSelected ? "source-highlight-selected" : ""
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
  const sourcePanelRef = useRef<HTMLDivElement>(null);

  const [activeFilter, setActiveFilter] =
    useState<StatusFilter>("Confirmed");

  const [selectedRequirement, setSelectedRequirement] =
  useState<string | null>(null);

  const [selectedDomain, setSelectedDomain] =
  useState(project?.domain ?? "Web");

  if (!project?.analysis) {
    return (
      <section className="analysis-empty">
        <h1>No analysis available</h1>
        <p>Start a new project to analyse a client request.</p>
        <Link to="/new-project">Create a new project</Link>
      </section>
    );
  }

  const { analysis } = project;

  const confirmedCount = analysis.confirmed.length;
  const unclearCount = analysis.unclear.length;
  const missingCount = analysis.missing.length;

  const totalRequirements =
    confirmedCount + unclearCount + missingCount;

  const coverage =
    totalRequirements === 0
      ? 0
      : Math.round((confirmedCount / totalRequirements) * 100);

  const findings: Record<StatusFilter, Requirement[]> = {
    Confirmed: analysis.confirmed,
    Unclear: analysis.unclear,
    Missing: analysis.missing,
  };

  const activeFindings = findings[activeFilter];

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
  analysis,
  selectedRequirement,
  (quote) => {
    setSelectedRequirement(quote);

    if (analysis.confirmed.some(
      (item) => item.source_quote?.toLowerCase() === quote.toLowerCase()
    )) {
      setActiveFilter("Confirmed");
    } else if (analysis.unclear.some(
      (item) => item.source_quote?.toLowerCase() === quote.toLowerCase()
    )) {
      setActiveFilter("Unclear");
    } else if (analysis.missing.some(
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
        className={`domain-option ${
          selectedDomain === domain ? "domain-option-active" : ""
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

          <div className="findings-list" role="tabpanel">
            {activeFindings.length === 0 ? (
              <div className="findings-empty">
                <StatusIcon size={25} />
                <h3>No {activeFilter.toLowerCase()} findings</h3>
                <p>There are no findings in this category.</p>
              </div>
            ) : 
(
  activeFindings.map((item, index) => (
    <article
  className={`finding-card finding-${activeFilter.toLowerCase()} ${
    selectedRequirement?.toLowerCase() === item.source_quote?.toLowerCase()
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
          </div>
        </div>

        <span className={`priority-tag priority-${item.priority.toLowerCase()}`}>
          {item.priority}
        </span>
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
</section>
</div>
</div>
);
}


import { useLocation, Link } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  CircleHelp,
  CircleAlert,
} from "lucide-react";
import type { AnalysisResponse } from "../services/analysisService";

interface AnalysisPageState {
  projectName: string;
  clientRequest: string;
  additionalContext: string;
  domain: string;
  analysis: AnalysisResponse;
}

export default function AnalysisPage() {
  const location = useLocation();
  const project = location.state as AnalysisPageState | null;

  if (!project?.analysis) {
    return (
      <section>
        <p className="eyebrow">BRIEFREADY WORKSPACE</p>
        <h1>No analysis available</h1>
        <p>Start a new project to analyse a client request.</p>
        <Link to="/new-project">Create a new project</Link>
      </section>
    );
  }

  const { analysis } = project;

  const groups = [
    {
      title: "Confirmed requirements",
      items: analysis.confirmed,
      icon: CheckCircle2,
      className: "confirmed",
    },
    {
      title: "Unclear requirements",
      items: analysis.unclear,
      icon: CircleHelp,
      className: "unclear",
    },
    {
      title: "Missing requirements",
      items: analysis.missing,
      icon: CircleAlert,
      className: "missing",
    },
  ];

  return (
    <div className="analysis-page">
      <Link to="/new-project" className="back-link">
        <ArrowLeft size={16} />
        Back to project intake
      </Link>

      <div className="intake-heading">
        <p className="eyebrow">BRIEFREADY WORKSPACE / ANALYSIS</p>
        <h1>{project.projectName}</h1>
        <p>Review what the client has specified and what still needs clarification.</p>
      </div>

      <section className="analysis-summary">
        <h2>Project summary</h2>
        <p>{analysis.project_summary}</p>
        <span>Domain: {project.domain}</span>
      </section>

      <div className="analysis-groups">
        {groups.map((group) => {
          const Icon = group.icon;

          return (
            <section
              className={`analysis-group ${group.className}`}
              key={group.title}
            >
              <div className="analysis-group-heading">
                <Icon size={20} />
                <h2>{group.title}</h2>
                <span>{group.items.length}</span>
              </div>

              {group.items.length === 0 ? (
                <p>No requirements in this category.</p>
              ) : (
                group.items.map((item, index) => (
                  <article className="requirement-card" key={`${item.requirement}-${index}`}>
                    <div className="requirement-card-top">
                      <h3>{item.requirement}</h3>
                      <span className="priority-label">
                        {item.priority} priority
                      </span>
                    </div>

                    <p>{item.reason}</p>

                    {item.source_quote && (
                      <blockquote>
                        <span>Source evidence</span>
                        “{item.source_quote}”
                      </blockquote>
                    )}

                    <div className="requirement-meta">
                      <span>Status: {item.status}</span>
                      <span>
                        Confidence: {Math.round(item.confidence * 100)}%
                      </span>
                    </div>

                    {item.clarification_question && (
                      <div className="clarification-question">
                        <strong>Question to clarify</strong>
                        <p>{item.clarification_question}</p>
                      </div>
                    )}
                  </article>
                ))
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}

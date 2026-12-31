

import { useState } from "react";
import {
  createProject,
  type AnalysisDomain,
  analyseAndMatchProject,
} from "../services/analysisService";
import {
  ArrowLeft,
  ArrowRight,
  FileText,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import "./NewProjectPage.css";

export default function NewProjectPage() {
  const navigate = useNavigate();

  const [projectName, setProjectName] = useState("");
  const [clientRequest, setClientRequest] = useState("");
  const [additionalContext, setAdditionalContext] = useState("");
  const [domain, setDomain] = useState("auto");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");


  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (projectName.trim().length < 3 || projectName.trim().length > 100) {
      setError("Project name must be between 3 and 100 characters.");
      return;
    }

    if (clientRequest.trim().length < 20 || clientRequest.trim().length > 5000) {
      setError("The original request must be between 20 and 5,000 characters.");
      return;
    }

    if (additionalContext.trim().length > 3000) {
      setError("Additional context cannot exceed 3,000 characters.");
      return;
    }

    setError("");
    setIsSubmitting(true);

    const domainMap: Record<string, AnalysisDomain> = {
      auto: "Other",
      web: "Web",
      mobile: "Mobile",
      branding: "Branding",
    };

    try {
      const projectData = {
        project_name: projectName.trim(),
        original_request: clientRequest.trim(),
        additional_context: additionalContext.trim(),
        domain: domainMap[domain] ?? "Other",
      };

      const createdProject = await createProject(projectData);

      const result = await analyseAndMatchProject(
        createdProject.project.id
      );
      navigate("/analysis", {
        state: {
          projectName: projectName.trim(),
          projectId: createdProject.project.id,
          clientRequest: clientRequest.trim(),
          additionalContext: additionalContext.trim(),
          domain: createdProject.project.domain,
          analysis: result,
        },
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong while analysing the request."
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="new-project-page">
      <Link to="/" className="back-link">
        <ArrowLeft size={16} />
        Back to projects
      </Link>

      <div className="intake-heading">
        <div className="intake-step-label">
          <span>STEP 01</span>
          <span className="intake-step-line" />
          PROJECT INTAKE
        </div>

        <h1>Start with the conversation.</h1>

        <p>
          Every clear project begins with understanding what the
          client actually wants. Start with their original words.
        </p>
      </div>

      <div className="intake-layout">
        <form className="intake-form" onSubmit={handleSubmit}>
          <div className="form-section-heading">
            <div className="form-section-icon">
              <FileText size={19} />
            </div>
            <div>
              <h2>Project information</h2>
              <p>Give this project a name and share the request.</p>
            </div>
          </div>

          <div className="form-field">
            <label htmlFor="project-name">
              Project name <span>*</span>
            </label>

            <input
              id="project-name"
              type="text"
              placeholder="e.g. Crumb & Co. Website"
              value={projectName}
              onChange={(event) => setProjectName(event.target.value)}
              maxLength={120}
            />
          </div>

          <div className="form-field">
            <label htmlFor="client-request">
              Original client request <span>*</span>
            </label>

            <p className="field-hint">
              Paste the client's actual message. Don't rewrite or
              simplify it.
            </p>

            <textarea
              id="client-request"
              placeholder="Paste the client's request here..."
              value={clientRequest}
              onChange={(event) => setClientRequest(event.target.value)}
              rows={9}
              maxLength={12000}
            />

            <div className="character-count">
              {clientRequest.length} / 12,000 characters
            </div>
          </div>

          <div className="form-field">
            <label htmlFor="additional-context">
              Additional context
              <span className="optional-label">Optional</span>
            </label>

            <p className="field-hint">
              Add background, existing decisions, constraints, or
              other information not included in the original request.
            </p>

            <textarea
              id="additional-context"
              placeholder="Add any useful background information..."
              value={additionalContext}
              onChange={(event) =>
                setAdditionalContext(event.target.value)
              }
              rows={4}
              maxLength={5000}
            />
          </div>

          <div className="form-field">
            <label htmlFor="project-domain">
              Project domain
            </label>

            <p className="field-hint">
              BriefReady can suggest a domain from the request.
              You can change it.
            </p>

            <select
              id="project-domain"
              value={domain}
              onChange={(event) => setDomain(event.target.value)}
            >
              <option value="auto">Detect automatically</option>
              <option value="web">Web development</option>
              <option value="mobile">Mobile application</option>
              <option value="branding">Branding and identity</option>
            </select>
          </div>

          {error && (
            <div className="form-error" role="alert">
              {error}
            </div>
          )}

          <div className="intake-submit-area">
            <div className="privacy-note">
              <ShieldCheck size={17} />
              <span>Only include information necessary for this project.</span>
            </div>

            <button
              className="intake-submit-button"
              type="submit"
              disabled={isSubmitting}
            >
              <Sparkles size={16} />
              {isSubmitting ? "Analysing request..." : "Analyse request"}
              {!isSubmitting && <ArrowRight size={16} />}
            </button>
          </div>
        </form>

        <aside className="intake-aside">
          <div className="aside-number">01</div>
          <h2>Start with what was actually said.</h2>
          <p>
            BriefReady separates client statements from assumptions,
            identifies missing details, and highlights contradictions.
          </p>

          <div className="aside-divider" />

          <div className="aside-point">
            <span>01</span>
            <div>
              <strong>Preserve the evidence</strong>
              <p>Keep the original client wording intact.</p>
            </div>
          </div>

          <div className="aside-point">
            <span>02</span>
            <div>
              <strong>Identify uncertainty</strong>
              <p>Find gaps before they become costly mistakes.</p>
            </div>
          </div>

          <div className="aside-point">
            <span>03</span>
            <div>
              <strong>Make informed decisions</strong>
              <p>Turn open questions into actionable next steps.</p>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

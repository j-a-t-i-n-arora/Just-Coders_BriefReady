
import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import {
    generateProjectBrief,
    downloadProjectBriefPDF,
    downloadProjectBriefDOCX,
    type GenerateProjectBriefResponse,
} from "../services/analysisService";
import "./BriefPage.css";

type Data = Record<string, unknown>;

function asObject(value: unknown): Data {
    return value && typeof value === "object" && !Array.isArray(value)
        ? value as Data
        : {};
}

function asArray(value: unknown): Data[] {
    return Array.isArray(value) ? value.map(asObject) : [];
}

function asText(value: unknown, fallback = ""): string {
    return typeof value === "string" ? value : fallback;
}

function RequirementCard({ item }: { item: Data }) {
    return (
        <article className="brief-requirement">
            <div className="brief-requirement-top">
                <strong>{asText(item.requirement, asText(item.deliverable, "Requirement"))}</strong>
                <span className={`brief-priority ${asText(item.priority, "Medium").toLowerCase()}`}>
                    {asText(item.priority, "Medium")}
                </span>
            </div>
            {asText(item.reason) && <p>{asText(item.reason)}</p>}
            {asText(item.source_quote) && (
                <blockquote>“{asText(item.source_quote)}”</blockquote>
            )}
            {asText(item.acceptance_criteria) && (
                <p><strong>Acceptance criteria:</strong> {asText(item.acceptance_criteria)}</p>
            )}
        </article>
    );
}

export default function BriefPage() {
    const location = useLocation();
    const projectId = (location.state as { projectId?: string } | null)?.projectId;

    const [brief, setBrief] = useState<GenerateProjectBriefResponse | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [copyMessage, setCopyMessage] = useState("");

    const [downloadLoading, setDownloadLoading] = useState<"pdf" | "docx" | null>(null);
    const [downloadError, setDownloadError] = useState("");

    async function handleDownload(format: "pdf" | "docx") {
        if (!projectId) return;

        setDownloadLoading(format);
        setDownloadError("");

        try {
            if (format === "pdf") {
                await downloadProjectBriefPDF(projectId);
            } else {
                await downloadProjectBriefDOCX(projectId);
            }
        } catch (error) {
            setDownloadError(
                error instanceof Error ? error.message : "Download failed."
            );
        } finally {
            setDownloadLoading(null);
        }
    }

    useEffect(() => {
        async function loadBrief() {
            if (!projectId) {
                setError("Project ID is missing. Please open the brief from a project.");
                setLoading(false);
                return;
            }

            try {
                const result = await generateProjectBrief(projectId);
                setBrief(result);
            } catch (err) {
                setError(err instanceof Error ? err.message : "Unable to generate project brief.");
            } finally {
                setLoading(false);
            }
        }

        loadBrief();
    }, [projectId]);

    if (loading) {
        return <section className="brief-state"><h1>Preparing your project brief...</h1></section>;
    }

    if (error) {
        return <section className="brief-state"><h1>Project Brief</h1><p>{error}</p></section>;
    }

    if (!brief) return null;

    const content = asObject(brief.brief_content);
    const overview = asObject(content.project_overview);
    const scope = asObject(content.agreed_scope);
    const guidance = asObject(content.domain_delivery_guidance);
    const discovery = asObject(content.client_discovery);
    const unresolved = asObject(content.unresolved_requirements);
    const approval = asObject(content.approval_information);

    const confirmed = asArray(scope.requirements);
    const deliverables = asArray(content.deliverables_checklist);
    const unresolvedItems = asArray(unresolved.requirements);
    const contradictions = asArray(content.contradictions);
    const conflicts = asArray(content.potential_conflicts);
    const responses = asArray(discovery.responses);
    const visualPreferences = asArray(discovery.visual_preferences);
    const focusAreas = Array.isArray(guidance.focus_areas) ? guidance.focus_areas : [];
    const criteria = Array.isArray(guidance.acceptance_criteria_examples)
        ? guidance.acceptance_criteria_examples : [];

    const projectName = asText(overview.project_name, "Project Brief");
    const domain = asText(overview.domain, "Project");
    const summary = asText(overview.project_summary);

    async function copyBrief() {
        try {
            await navigator.clipboard.writeText(JSON.stringify(content, null, 2));
            setCopyMessage("Brief copied!");
        } catch {
            setCopyMessage("Unable to copy brief.");
        }
    }

    return (
        <main className="brief-page">
            <div className="brief-heading">
                <div>
                    <p className="brief-eyebrow">STEP 4 · BRIEF & APPROVAL</p>
                    <h1>Project brief</h1>
                    <p>Review the scope, resolve open decisions, and record acknowledgements.</p>
                </div>
                <span className="brief-status">{brief.approval_status}</span>
            </div>

            <section className="brief-project-banner">
                <div>
                    <span className="brief-domain">{domain} project</span>
                    <h2>{projectName}</h2>
                    <p>Version {brief.version} · {brief.approval_status} approval</p>
                </div>
                <button type="button" onClick={copyBrief}>Copy brief</button>
                {copyMessage && <span className="brief-copy-message">{copyMessage}</span>}

                <button
                    type="button"
                    disabled={downloadLoading !== null}
                    onClick={() => void handleDownload("pdf")}
                >
                    {downloadLoading === "pdf" ? "Preparing PDF..." : "Download PDF"}
                </button>

                <button
                    type="button"
                    disabled={downloadLoading !== null}
                    onClick={() => void handleDownload("docx")}
                >
                    {downloadLoading === "docx" ? "Preparing DOCX..." : "Download DOCX"}
                </button>

                {downloadError && (
                    <p className="brief-download-error">{downloadError}</p>
                )}
            </section>

            <div className="brief-layout">
                <div className="brief-main-column">
                    <section className="brief-card">
                        <h2>Project summary</h2>
                        <p>{summary || "Project summary has not been provided."}</p>
                    </section>

                    <section className="brief-card">
                        <div className="brief-section-heading">
                            <h2>Confirmed scope</h2>
                            <span className="brief-confirmed-tag">{confirmed.length} confirmed</span>
                        </div>
                        <p className="brief-muted">{asText(scope.description)}</p>
                        {confirmed.length ? confirmed.map((item, index) => (
                            <RequirementCard key={index} item={item} />
                        )) : <p>No confirmed requirements are available yet.</p>}
                    </section>

                    <section className="brief-card">
                        <h2>Deliverables checklist</h2>
                        {deliverables.length ? deliverables.map((item, index) => (
                            <div className="brief-deliverable" key={index}>
                                <span>{asText(item.deliverable, "Deliverable")}</span>
                                <span>{asText(item.priority, "Medium")} · {asText(item.status, "To be delivered")}</span>
                                {asText(item.acceptance_criteria) && <p>{asText(item.acceptance_criteria)}</p>}
                            </div>
                        )) : <p>No deliverables are available yet.</p>}
                    </section>

                    <section className="brief-card">
                        <h2>Client discovery</h2>
                        <h3>Responses</h3>
                        {responses.length ? responses.map((item, index) => (
                            <div className="brief-detail-row" key={index}>
                                <strong>{asText(item.question, `Response ${index + 1}`)}</strong>
                                <p>{asText(item.answer, JSON.stringify(item.answer_data ?? ""))}</p>
                            </div>
                        )) : <p>No client responses are available.</p>}

                        <h3>Visual preferences</h3>
                        {visualPreferences.length ? visualPreferences.map((item, index) => (
                            <div className="brief-detail-row" key={index}>
                                <strong>{asText(item.name, asText(item.sample_name, "Visual preference"))}</strong>
                                <p>{asText(item.feedback, asText(item.preference, ""))}</p>
                                {asText(item.explanation) && <p>{asText(item.explanation)}</p>}
                            </div>
                        )) : <p>No visual preferences are available.</p>}
                    </section>

                    <section className="brief-card">
                        <h2>Domain delivery guidance</h2>
                        <p className="brief-muted">{asText(guidance.note)}</p>
                        <h3>Focus areas</h3>
                        <ul>{focusAreas.map((item, index) => <li key={index}>{String(item)}</li>)}</ul>
                        <h3>Acceptance criteria examples</h3>
                        <ul>{criteria.map((item, index) => <li key={index}>{String(item)}</li>)}</ul>
                    </section>

                    <section className="brief-card">
                        <h2>Original client request</h2>
                        <p>{asText(overview.original_client_request, "Not available.")}</p>
                        {asText(overview.additional_context) && (
                            <>
                                <h3>Additional context</h3>
                                <p>{asText(overview.additional_context)}</p>
                            </>
                        )}
                    </section>
                </div>

                <aside className="brief-side-column">
                    <section className="brief-card brief-unresolved-card">
                        <h2>Resolve before approval ({unresolvedItems.length + contradictions.length + conflicts.length})</h2>
                        {unresolvedItems.map((item, index) => (
                            <div className="brief-side-item" key={`u-${index}`}>
                                <strong>{asText(item.requirement, "Unresolved requirement")}</strong>
                                <p>{asText(item.status, "Needs clarification")}</p>
                                {asText(item.clarification_question) && <p>{asText(item.clarification_question)}</p>}
                            </div>
                        ))}
                        {contradictions.map((item, index) => (
                            <div className="brief-side-item" key={`c-${index}`}>
                                <strong>Contradiction</strong>
                                <p>{asText(item.explanation)}</p>
                            </div>
                        ))}
                        {conflicts.map((item, index) => (
                            <div className="brief-side-item" key={`p-${index}`}>
                                <strong>Potential conflict</strong>
                                <p>{asText(item.explanation)}</p>
                            </div>
                        ))}
                        {!unresolvedItems.length && !contradictions.length && !conflicts.length && (
                            <p>No unresolved items reported.</p>
                        )}
                    </section>

                    <section className="brief-card">
                        <h2>Approval</h2>
                        <p>{asText(approval.status, brief.approval_status)}</p>
                        <p className="brief-muted">
                            Approval is an acknowledgement, not a legal signature.
                        </p>
                        <div className="brief-approval-row">
                            <strong>Project creator</strong>
                            <span>Review required</span>
                        </div>
                        <div className="brief-approval-row">
                            <strong>Client</strong>
                            <span>Pending</span>
                        </div>
                    </section>
                </aside>
            </div>
        </main>
    );
}

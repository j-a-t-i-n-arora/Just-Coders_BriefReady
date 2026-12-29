
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  ArrowUpRight,
  Plus,
  Search,
  FolderOpen,
  CircleHelp,
  FileCheck2,
  Sparkles,
  Clock3,
  MessageSquareText,
  ScanSearch,
  ClipboardCheck,
} from "lucide-react";
import "./ProjectsPage.css";

const projects = [
  {
    id: 1,
    name: "Crumb & Co. Website",
    client: "Crumb & Co.",
    domain: "Web",
    status: "Needs clarification",
    questions: 8,
    updated: "Today",
    nextStep: "Resolve online payment contradiction",
    nextStepType: "Conflict",
    progress: 38,
  },
  {
    id: 2,
    name: "Forma Fitness App",
    client: "Forma Fitness",
    domain: "Mobile",
    status: "Brief ready",
    questions: 0,
    updated: "Dec 24",
    nextStep: "Ready for final review",
    nextStepType: "Review",
    progress: 100,
  },
  {
    id: 3,
    name: "Northline Brand Identity",
    client: "Northline Coffee",
    domain: "Branding",
    status: "Brief ready",
    questions: 0,
    updated: "Dec 22",
    nextStep: "Client approval pending",
    nextStepType: "Approval",
    progress: 92,
  },
];

const activity = [
  {
    icon: MessageSquareText,
    title: "Client clarification needed",
    detail: "Crumb & Co. · Payment requirements",
    time: "Today",
  },
  {
    icon: ClipboardCheck,
    title: "Brief marked ready",
    detail: "Forma Fitness App",
    time: "Dec 24",
  },
  {
    icon: Sparkles,
    title: "Brand direction reviewed",
    detail: "Northline Brand Identity",
    time: "Dec 22",
  },
];

const stages = [
  { name: "Request", icon: MessageSquareText, count: 3 },
  { name: "Analysis", icon: ScanSearch, count: 1 },
  { name: "Discovery", icon: CircleHelp, count: 1 },
  { name: "Brief", icon: FileCheck2, count: 2 },
];

export default function ProjectsPage() {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");

  const filteredProjects = projects.filter((project) => {
    const matchesSearch =
      project.name.toLowerCase().includes(search.toLowerCase()) ||
      project.client.toLowerCase().includes(search.toLowerCase());

    const matchesStatus =
      statusFilter === "All" || project.status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const totalQuestions = projects.reduce(
    (total, project) => total + project.questions,
    0
  );

  const readyProjects = projects.filter(
    (project) => project.status === "Brief ready"
  ).length;

  const navigate = useNavigate();

  return (
    <div className="projects-page">
      <section className="welcome-section">
        <div className="welcome-copy">
          <div className="welcome-kicker">
            <span className="welcome-kicker-line" />
            THE CLIENT BRIEFING WORKSPACE
          </div>

          <h1>
            Clarity starts
            <br />
            <span>before the work.</span>
          </h1>

          <p>
            Turn scattered client requests into decisions your team
            can actually build on.
          </p>

            <button
            className="primary-button"
            onClick={() => navigate("/new-project")}
            >
            <Plus size={18} />
            New Project
            <ArrowRight size={16} />
            </button>
        </div>

        <div className="welcome-visual" aria-hidden="true">
          <div className="visual-orbit orbit-one" />
          <div className="visual-orbit orbit-two" />

          <div className="visual-document">
            <div className="document-top">
              <span />
              <span />
              <span />
            </div>

            <div className="document-line long" />
            <div className="document-line medium" />
            <div className="document-check">
              <span>✓</span>
              <div className="document-line" />
            </div>
            <div className="document-check">
              <span>✓</span>
              <div className="document-line short" />
            </div>
            <div className="document-check">
              <span>✓</span>
              <div className="document-line medium" />
            </div>
          </div>

          <div className="visual-stamp">
            <Sparkles size={21} />
          </div>
          <span className="visual-caption">From request to ready.</span>
        </div>
      </section>

      <section className="journey-section">
        <div className="journey-heading">
          <div>
            <span className="section-index">01 / WORKFLOW</span>
            <h2>Your project journey</h2>
          </div>
          <span className="journey-note">A clearer path from day one</span>
        </div>

        <div className="journey-track">
          {stages.map((stage, index) => {
            const Icon = stage.icon;

            return (
              <div className="journey-stage" key={stage.name}>
                <div className="journey-stage-main">
                  <div className={`journey-icon stage-${index + 1}`}>
                    <Icon size={18} />
                  </div>
                  <div>
                    <span className="journey-stage-name">{stage.name}</span>
                    <span className="journey-stage-count">
                      {stage.count} projects
                    </span>
                  </div>
                </div>

                {index < stages.length - 1 && (
                  <ArrowRight className="journey-arrow" size={17} />
                )}
              </div>
            );
          })}
        </div>
      </section>

      <section className="workspace-overview">
        <div className="overview-intro">
          <div>
            <span className="section-index">02 / AT A GLANCE</span>
            <h2>Your workspace</h2>
          </div>
          <span className="overview-caption">A snapshot of current work</span>
        </div>

        <div className="overview-grid">
          <article className="overview-card">
            <div className="overview-card-top">
              <span>Active projects</span>
              <FolderOpen size={19} />
            </div>
            <strong>{projects.length}</strong>
            <span className="overview-footnote">Across all project types</span>
          </article>

          <article className="overview-card attention-card">
            <div className="overview-card-top">
              <span>Open decisions</span>
              <CircleHelp size={19} />
            </div>
            <strong>{totalQuestions}</strong>
            <span className="overview-footnote">
              Need client clarification
            </span>
          </article>

          <article className="overview-card">
            <div className="overview-card-top">
              <span>Briefs ready</span>
              <FileCheck2 size={19} />
            </div>
            <strong>{readyProjects}</strong>
            <span className="overview-footnote">Ready for review</span>
          </article>
        </div>
      </section>

      <section className="projects-section">
        <div className="projects-section-heading">
          <div>
            <span className="section-index">03 / PROJECT SPACE</span>
            <h2>Where things stand.</h2>
            <p>Every project, its current state, and what needs attention.</p>
          </div>

        </div>

        <div className="project-toolbar">
          <label className="search-control">
            <Search size={17} />
            <input
              type="search"
              placeholder="Find a project..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </label>

          <select
            className="project-filter"
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            aria-label="Filter projects by status"
          >
            <option value="All">All projects</option>
            <option value="Needs clarification">Needs clarification</option>
            <option value="Brief ready">Brief ready</option>
          </select>
        </div>

        <div className="project-collection">
          {filteredProjects.length > 0 ? (
            filteredProjects.map((project) => (
              <article className="project-card" key={project.id}>
                <div className="project-card-main">
                  <div className="project-card-identity">
                    <span className="project-number">
                      {String(project.id).padStart(2, "0")}
                    </span>
                    <div>
                      <span className="project-domain">{project.domain}</span>
                      <h3>{project.name}</h3>
                      <p>{project.client}</p>
                    </div>
                  </div>

                  <div className="project-card-progress">
                    <div className="progress-heading">
                      <span>Brief progress</span>
                      <strong>{project.progress}%</strong>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill"
                        style={{ width: `${project.progress}%` }}
                      />
                    </div>
                  </div>

                  <div className="project-card-next">
                    <span className="next-label">NEXT STEP</span>
                    <span
                      className={`next-type ${
                        project.nextStepType === "Conflict" ? "conflict" : ""
                      }`}
                    >
                      {project.nextStepType}
                    </span>
                    <p>{project.nextStep}</p>
                  </div>
                </div>

                <div className="project-card-footer">
                  <span
                    className={`project-status ${
                      project.status === "Brief ready" ? "ready" : "attention"
                    }`}
                  >
                    {project.status}
                  </span>

                  <span className="project-updated">
                    <Clock3 size={13} />
                    {project.updated}
                  </span>

                  <button className="text-button">
                    Open project <ArrowUpRight size={16} />
                  </button>
                </div>
              </article>
            ))
          ) : (
            <div className="empty-state">
              <Search size={24} />
              <h3>No matching projects</h3>
              <p>Try another search or change the project filter.</p>
            </div>
          )}
        </div>
      </section>

      <section className="activity-section">
        <div className="activity-heading">
          <div>
            <span className="section-index">04 / RECENT ACTIVITY</span>
            <h2>Latest movement</h2>
          </div>
          <span className="activity-caption">Across your workspace</span>
        </div>

        <div className="activity-list">
          {activity.map((item, index) => {
            const Icon = item.icon;

            return (
              <div className="activity-item" key={index}>
                <div className="activity-icon">
                  <Icon size={17} />
                </div>
                <div className="activity-description">
                  <strong>{item.title}</strong>
                  <span>{item.detail}</span>
                </div>
                <span className="activity-time">{item.time}</span>
              </div>
            );
          })}
        </div>
      </section>

      <footer className="projects-footer">
        <span>BRIEFREADY / MAKE EVERY DECISION COUNT.</span>
        <span>Clear requests. Confident projects.</span>
      </footer>
    </div>
  );
}

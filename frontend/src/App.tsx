
import NewProjectPage from "./pages/NewProjectPage";
import ReviewQuestionsPage from "./pages/ReviewQuestionsPage";
import AnalysisPage from "./pages/AnalysisPage";
import { useLocation } from "react-router-dom";
import "./App.css";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import AppLayout from "./components/layout/AppLayout";
import ProjectsPage from "./pages/ProjectsPage";

function PlaceholderPage({ title }: { title: string }) {
  const location = useLocation();

  if (title === "Requirement Analysis") {
    const project = location.state as
      | {
          projectName: string;
          clientRequest: string;
          additionalContext: string;
          domain: string;
        }
      | null;

    return (
      <section>
        <p className="eyebrow">BRIEFREADY WORKSPACE</p>
        <h1>Requirement Analysis</h1>

        {project ? (
          <>
            <h2>{project.projectName}</h2>

            <h3>Original client request</h3>
            <p>{project.clientRequest}</p>

            {project.additionalContext && (
              <>
                <h3>Additional context</h3>
                <p>{project.additionalContext}</p>
              </>
            )}

            <h3>Selected domain</h3>
            <p>{project.domain}</p>
          </>
        ) : (
          <p>No project request was provided. Start by creating a new project.</p>
        )}
      </section>
    );
  }

  return (
    <section>
      <p className="eyebrow">BRIEFREADY WORKSPACE</p>
      <h1>{title}</h1>
      <p>This workspace section is being built.</p>
    </section>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<ProjectsPage />} />
          <Route path="/analysis" element={<AnalysisPage />} />
          <Route
  path="/review-questions"
  element={<ReviewQuestionsPage />}
/>
          <Route
            path="/client-session"
            element={<PlaceholderPage title="Client Session" />}
          />
          <Route
            path="/brief"
            element={<PlaceholderPage title="Project Brief" />}
          />
          <Route path="/new-project" element={<NewProjectPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

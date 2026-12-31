
import GuidedDiscoveryPage from "./pages/GuidedDiscoveryPage";
import NewProjectPage from "./pages/NewProjectPage";
import ReviewQuestionsPage from "./pages/ReviewQuestionsPage";
import AnalysisPage from "./pages/AnalysisPage";
import BriefPage from "./pages/BriefPage";
import ClientSessionPage from "./pages/ClientSessionPage";
import "./App.css";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import AppLayout from "./components/layout/AppLayout";
import ProjectsPage from "./pages/ProjectsPage";



export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/guided-discovery"
          element={<GuidedDiscoveryPage />}
        />
        <Route element={<AppLayout />}>
          <Route path="/" element={<ProjectsPage />} />
          <Route path="/analysis" element={<AnalysisPage />} />
          <Route
            path="/review-questions"
            element={<ReviewQuestionsPage />}
          />
          <Route path="/client-session" element={<ClientSessionPage />} />
          <Route path="/brief" element={<BriefPage />} />
          <Route path="/new-project" element={<NewProjectPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

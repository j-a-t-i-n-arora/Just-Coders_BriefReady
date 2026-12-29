
import { Outlet, useLocation } from "react-router-dom";
import Sidebar from "./Sidebar";

const pageNames: Record<string, string> = {
  "/": "Projects",
  "/analysis": "Analysis",
  "/client-session": "Client Session",
  "/brief": "Project Brief",
};

export default function AppLayout() {
  const location = useLocation();

  const currentPage =
    pageNames[location.pathname] ?? "Workspace";

  return (
    <div className="app-layout">
      <Sidebar />

      <div className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-separator">/</span>
            <strong>{currentPage}</strong>
          </div>

          <div className="workspace-indicator">
            <span className="status-dot" />
            Development workspace
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}


import { NavLink } from "react-router-dom";
import {
  FileCheck2,
  Folder,
  ChartNoAxesCombined,
  MessageCircle,
  FileText,
} from "lucide-react";

const navigation = [
  { label: "Projects", path: "/", icon: Folder },
  { label: "Analysis", path: "/analysis", icon: ChartNoAxesCombined },
  { label: "Client Session", path: "/client-session", icon: MessageCircle },
  { label: "Brief", path: "/brief", icon: FileText },
];

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-icon">
          <FileCheck2 size={21} />
        </div>
        <span>BriefReady</span>
      </div>

      <div className="sidebar-section-label">WORKSPACE</div>

      <nav className="sidebar-navigation">
        {navigation.map(({ label, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === "/"}
            className={({ isActive }) =>
              `sidebar-link ${isActive ? "active" : ""}`
            }
          >
            <Icon size={18} strokeWidth={1.8} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-avatar">BR</div>
        <div>
          <strong>BriefReady</strong>
          <span>Demo workspace</span>
        </div>
      </div>
    </aside>
  );
}

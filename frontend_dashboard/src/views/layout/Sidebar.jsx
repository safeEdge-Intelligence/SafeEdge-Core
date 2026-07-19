import { NavLink } from "react-router-dom";
import { RESOURCES } from "../../models/resources";

const SECTIONS = ["Core", "Extended", "SCADA"];

export default function Sidebar() {
  return (
    <nav className="sidebar">
      <div className="sidebar-brand">SafeEdge Intelligence</div>

      <div className="sidebar-section">
        <div className="sidebar-section-title">Tools</div>
        <NavLink to="/ai-prediction" className={({ isActive }) => `sidebar-link${isActive ? " active" : ""}`}>
          AI Risk Prediction
        </NavLink>
      </div>

      {SECTIONS.map((section) => (
        <div key={section} className="sidebar-section">
          <div className="sidebar-section-title">{section}</div>
          {RESOURCES.filter((resource) => resource.section === section).map((resource) => (
            <NavLink
              key={resource.key}
              to={`/resources/${resource.key}`}
              className={({ isActive }) => `sidebar-link${isActive ? " active" : ""}`}
            >
              {resource.label}
            </NavLink>
          ))}
        </div>
      ))}
    </nav>
  );
}

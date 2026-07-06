import { Link, Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";
import HealthBadge from "../components/HealthBadge";

export default function AppLayout() {
  return (
    <div className="app-shell">
      <Sidebar />
      <div className="app-main">
        <header className="app-header">
          <Link to="/" className="app-header-title">
            Plant Data Explorer
          </Link>
          <HealthBadge />
        </header>
        <main className="app-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

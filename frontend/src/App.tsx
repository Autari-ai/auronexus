import { Link, Outlet, useLocation } from "react-router-dom";
import clsx from "clsx";

const NAV = [
  { to: "/models", label: "Models" },
  { to: "/abilities", label: "Abilities" },
  { to: "/mcps", label: "MCP Servers" },
  { to: "/a2a", label: "A2A Endpoints" },
  { to: "/tools", label: "Tools" },
  { to: "/agents", label: "Agents" },
  { to: "/tasks", label: "Tasks" },
  { to: "/crews", label: "Crews" },
  { to: "/chat", label: "Chat" },
  { to: "/monitor", label: "Monitor" },
  { to: "/calendar", label: "Calendar" },
  { to: "/oversight", label: "Oversight" },
];

export default function App() {
  const loc = useLocation();
  return (
    <div className="min-h-screen flex">
      <aside className="w-56 border-r border-line bg-white p-4">
        <h1 className="text-lg font-medium mb-6">Auronexus</h1>
        <nav className="flex flex-col gap-1 text-sm">
          {NAV.map(n => (
            <Link key={n.to} to={n.to}
              className={clsx("px-2 py-1 rounded hover:bg-canvas",
                loc.pathname.startsWith(n.to) && "bg-canvas font-medium")}>
              {n.label}
            </Link>
          ))}
        </nav>
      </aside>
      <main className="flex-1 p-8 overflow-auto"><Outlet /></main>
    </div>
  );
}

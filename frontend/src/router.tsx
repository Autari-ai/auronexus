import { createBrowserRouter, Navigate } from "react-router-dom";
import App from "./App";
import Login from "./pages/Login";
import Models from "./pages/Models";
import Placeholder from "./pages/Placeholder";
import RequireSession from "./components/RequireSession";

export const router = createBrowserRouter([
  { path: "/login", element: <Login /> },
  {
    element: <RequireSession />,
    children: [
      {
        path: "/",
        element: <App />,
        children: [
          { index: true, element: <Navigate to="/models" replace /> },
          { path: "models", element: <Models /> },
          { path: "abilities", element: <Placeholder name="Abilities" /> },
          { path: "mcps", element: <Placeholder name="MCP Servers" /> },
          { path: "a2a", element: <Placeholder name="A2A Endpoints" /> },
          { path: "tools", element: <Placeholder name="Tools" /> },
          { path: "agents", element: <Placeholder name="Agents" /> },
          { path: "tasks", element: <Placeholder name="Tasks" /> },
          { path: "crews", element: <Placeholder name="Crews" /> },
          { path: "chat", element: <Placeholder name="Chat" /> },
          { path: "monitor", element: <Placeholder name="Monitor" /> },
          { path: "calendar", element: <Placeholder name="Calendar" /> },
          { path: "oversight", element: <Placeholder name="Oversight" /> },
        ],
      },
    ],
  },
]);

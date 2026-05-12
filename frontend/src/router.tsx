import { createBrowserRouter, Navigate } from "react-router-dom";
import App from "./App";
import Login from "./pages/Login";
import Models from "./pages/Models";
import Abilities from "./pages/Abilities";
import MCPServers from "./pages/MCPServers";
import A2AEndpoints from "./pages/A2AEndpoints";
import Tools from "./pages/Tools";
import Agents from "./pages/Agents";
import Tasks from "./pages/Tasks";
import Crews from "./pages/Crews";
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
          { path: "abilities", element: <Abilities /> },
          { path: "mcps", element: <MCPServers /> },
          { path: "a2a", element: <A2AEndpoints /> },
          { path: "tools", element: <Tools /> },
          { path: "agents", element: <Agents /> },
          { path: "tasks", element: <Tasks /> },
          { path: "crews", element: <Crews /> },
          { path: "chat", element: <Placeholder name="Chat" /> },
          { path: "monitor", element: <Placeholder name="Monitor" /> },
          { path: "calendar", element: <Placeholder name="Calendar" /> },
          { path: "oversight", element: <Placeholder name="Oversight" /> },
        ],
      },
    ],
  },
]);

import { useEffect } from "react";
import { Navigate, Outlet } from "react-router-dom";

import { useSession } from "@/store/session";

export default function RequireSession() {
  const { status, refresh } = useSession();
  useEffect(() => { if (!status) refresh(); }, [status, refresh]);
  if (!status) return <div className="p-8">Loading…</div>;
  if (!status.unlocked) return <Navigate to="/login" replace />;
  return <Outlet />;
}

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useSession } from "@/store/session";

export default function Login() {
  const { status, refresh, initialize, unlock } = useSession();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => { if (status?.unlocked) navigate("/models"); }, [status, navigate]);

  if (!status) return <div className="p-8">Loadingâ€¦</div>;

  const isFirstRun = !status.initialized;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      if (isFirstRun) {
        if (password !== confirm) { setError("Passwords don't match"); return; }
        await initialize(password);
      } else {
        await unlock(password);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-canvas">
      <form onSubmit={submit} className="bg-white border border-line rounded-xl p-8 w-96 space-y-4">
        <h1 className="text-xl font-medium">Auronexus</h1>
        <p className="text-sm text-muted">
          {isFirstRun
            ? "Create your master password. There is no recovery â€” store it safely."
            : "Enter your master password to unlock the vault."}
        </p>
        <input type="password" autoFocus required placeholder="Master password"
               className="w-full border border-line rounded px-3 py-2 text-sm"
               value={password} onChange={(e) => setPassword(e.target.value)} />
        {isFirstRun && (
          <input type="password" required placeholder="Confirm password"
                 className="w-full border border-line rounded px-3 py-2 text-sm"
                 value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        )}
        {error && <div className="text-sm text-hitl-fg">{error}</div>}
        <button type="submit" className="w-full bg-ember text-cream py-2 rounded text-sm">
          {isFirstRun ? "Create vault" : "Unlock"}
        </button>
      </form>
    </div>
  );
}

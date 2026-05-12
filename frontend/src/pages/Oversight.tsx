import { useState } from "react";

import { api } from "@/api/client";
import { useList } from "@/api/useResource";

type Item = { id: string; run_id: string; task_id: string; mode: string;
              state: string; draft_output: string };

export default function Oversight() {
  const pending = useList<Item>("/api/oversight?state=pending", "oversight_pending");
  const [reviewed, setReviewed] = useState<string | null>(null);
  const [revised, setRevised] = useState<string>("");

  async function decide(item: Item, decision: "approve" | "reject") {
    await api.post(`/api/oversight/${item.id}/${decision}`,
                   { decision, revised_output: revised || null });
    setRevised(""); setReviewed(null);
    pending.refetch();
  }

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-medium">Oversight inbox</h2>
      <div className="space-y-3">
        {(pending.data ?? []).map(item => (
          <div key={item.id} className="border border-line bg-white rounded p-4">
            <div className="flex justify-between items-start mb-2">
              <div>
                <span className={`text-xs px-2 py-0.5 rounded mr-2
                  ${item.mode === "HITL" ? "bg-hitl-bg text-hitl-fg" : "bg-hotl-bg text-hotl-fg"}`}>
                  {item.mode}
                </span>
                <span className="text-xs text-muted font-mono">run {item.run_id.slice(0,8)}</span>
              </div>
              <button onClick={() => { setReviewed(item.id === reviewed ? null : item.id); setRevised(item.draft_output); }}
                      className="text-sm text-blue-700 hover:underline">
                {reviewed === item.id ? "Close" : "Review"}
              </button>
            </div>
            <pre className="text-xs whitespace-pre-wrap mb-2">{item.draft_output.slice(0, 500)}</pre>
            {reviewed === item.id && (
              <>
                <textarea rows={6} className="w-full border border-line rounded p-2 text-xs font-mono mb-2"
                          value={revised} onChange={(e) => setRevised(e.target.value)} />
                <div className="flex gap-2">
                  <button onClick={() => decide(item, "approve")}
                          className="bg-hootl-bg text-hootl-fg text-sm px-3 py-1 rounded">Approve</button>
                  <button onClick={() => decide(item, "reject")}
                          className="bg-hitl-bg text-hitl-fg text-sm px-3 py-1 rounded">Reject</button>
                </div>
              </>
            )}
          </div>
        ))}
        {pending.data && pending.data.length === 0 && <p className="text-muted">No pending items.</p>}
      </div>
    </div>
  );
}

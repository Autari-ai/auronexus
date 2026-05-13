import { useState } from "react";

import { api } from "@/api/client";
import { useList } from "@/api/useResource";
import { useEventStream } from "@/ws/useEventStream";

type Crew = { id: string; name: string };
type Run = { id: string; crew_id: string | null; status: string; started_at: string; finished_at: string | null };

export default function Monitor() {
  const crews = useList<Crew>("/api/crews", "crews");
  const runs = useList<Run>("/api/runs", "runs");
  const [selectedCrew, setSelectedCrew] = useState<string>("");
  const [activeRun, setActiveRun] = useState<string | null>(null);
  const events = useEventStream(activeRun);

  async function kickoff() {
    if (!selectedCrew) return;
    const res = await api.post<{ run_id: string }>(`/api/crews/${selectedCrew}/kickoff`, { inputs: {} });
    setActiveRun(res.run_id);
    runs.refetch();
  }

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-medium">Monitor</h2>
      <div className="flex gap-2">
        <select className="border border-line rounded px-3 py-2 text-sm"
                value={selectedCrew} onChange={(e) => setSelectedCrew(e.target.value)}>
          <option value="">(select crew)</option>
          {crews.data?.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <button onClick={kickoff} disabled={!selectedCrew}
                className="bg-ember text-cream text-sm px-3 py-1 rounded">Kick off</button>
      </div>
      <div className="grid grid-cols-3 gap-4">
        <div className="col-span-1 border border-line bg-white rounded p-3 max-h-[70vh] overflow-auto">
          <h3 className="text-sm font-medium mb-2">Runs</h3>
          {(runs.data ?? []).slice().reverse().map(r => (
            <button key={r.id} onClick={() => setActiveRun(r.id)}
                    className={`block w-full text-left text-xs py-1 px-2 rounded hover:bg-canvas ${activeRun === r.id ? "bg-canvas" : ""}`}>
              <div className="font-mono truncate">{r.id.slice(0, 8)}</div>
              <div className="text-muted">{r.status} Â· {new Date(r.started_at).toLocaleTimeString()}</div>
            </button>
          ))}
        </div>
        <div className="col-span-2 border border-line bg-white rounded p-3 max-h-[70vh] overflow-auto font-mono text-xs">
          {events.length === 0
            ? <div className="text-muted">{activeRun ? "Waiting for eventsâ€¦" : "Select a run."}</div>
            : events.map((e, i) => (
                <div key={i} className="py-1 border-b border-line">
                  <span className="text-blue-700">{e.kind}</span>{" "}
                  <span>{JSON.stringify(e.payload).slice(0, 200)}</span>
                </div>
              ))
          }
        </div>
      </div>
    </div>
  );
}

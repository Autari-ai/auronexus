import { useEffect, useRef, useState } from "react";

import { api } from "@/api/client";
import { useList } from "@/api/useResource";
import { useEventStream } from "@/ws/useEventStream";

type Thread = { id: string; target_kind: "crew" | "agent"; target_id: string; title: string };
type Message = { id: string; role: "user" | "agent"; agent_id: string | null; content: string; ts: string; run_id: string | null };
type Agent = { id: string; name: string };
type Crew = { id: string; name: string };

export default function Chat() {
  const threads = useList<Thread>("/api/chat/threads", "threads");
  const agents = useList<Agent>("/api/agents", "agents");
  const crews = useList<Crew>("/api/crews", "crews");
  const [active, setActive] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [activeRun, setActiveRun] = useState<string | null>(null);
  const events = useEventStream(activeRun);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!active) return;
    api.get<Message[]>(`/api/chat/threads/${active}/messages`).then(setMessages);
  }, [active]);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, events]);

  async function newThread(target_kind: "crew" | "agent", target_id: string) {
    const r = await api.post<{ id: string }>("/api/chat/threads", { target_kind, target_id, title: "" });
    threads.refetch(); setActive(r.id); setMessages([]);
  }

  async function send() {
    if (!active || !draft.trim()) return;
    const text = draft; setDraft("");
    setMessages(prev => [...prev, { id: "tmp", role: "user", agent_id: null, content: text, ts: "", run_id: null }]);
    const res = await api.post<{ run_id: string }>(`/api/chat/threads/${active}/send`, { content: text });
    setActiveRun(res.run_id);
    // Poll for the new agent message every 2 s while events arrive
    const t = setInterval(() => {
      api.get<Message[]>(`/api/chat/threads/${active}/messages`).then(setMessages);
    }, 2000);
    setTimeout(() => clearInterval(t), 120_000);
  }

  return (
    <div className="grid grid-cols-4 gap-3 h-[80vh]">
      <aside className="col-span-1 border border-line bg-white rounded p-3 overflow-auto">
        <h3 className="text-sm font-medium mb-2">Threads</h3>
        <details>
          <summary className="text-xs cursor-pointer">+ New with agent</summary>
          {agents.data?.map(a => (
            <button key={a.id} onClick={() => newThread("agent", a.id)}
                    className="block w-full text-left text-xs px-2 py-1 hover:bg-canvas">{a.name}</button>
          ))}
        </details>
        <details>
          <summary className="text-xs cursor-pointer mt-2">+ New with crew</summary>
          {crews.data?.map(c => (
            <button key={c.id} onClick={() => newThread("crew", c.id)}
                    className="block w-full text-left text-xs px-2 py-1 hover:bg-canvas">{c.name}</button>
          ))}
        </details>
        <hr className="my-2 border-line"/>
        {threads.data?.map(t => (
          <button key={t.id} onClick={() => setActive(t.id)}
                  className={`block w-full text-left text-xs px-2 py-1 rounded hover:bg-canvas ${active === t.id ? "bg-canvas" : ""}`}>
            {t.target_kind}: {t.target_id.slice(0,8)}
          </button>
        ))}
      </aside>
      <main className="col-span-3 border border-line bg-white rounded p-4 flex flex-col">
        <div className="flex-1 overflow-auto space-y-2 text-sm">
          {messages.map(m => (
            <div key={m.id} className={m.role === "user" ? "text-right" : ""}>
              <span className={`inline-block px-3 py-2 rounded-lg max-w-[80%]
                ${m.role === "user" ? "bg-ember text-cream" : "bg-canvas"}`}>{m.content}</span>
            </div>
          ))}
          {activeRun && events.length > 0 && (
            <details className="text-xs text-muted">
              <summary>live trace ({events.length})</summary>
              {events.map((e, i) => <div key={i}>{e.kind}: {JSON.stringify(e.payload).slice(0, 120)}</div>)}
            </details>
          )}
          <div ref={bottom}/>
        </div>
        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="mt-3 flex gap-2">
          <input className="flex-1 border border-line rounded px-3 py-2 text-sm"
                 placeholder={active ? "Messageâ€¦" : "Pick or create a thread"}
                 disabled={!active} value={draft} onChange={(e) => setDraft(e.target.value)}/>
          <button type="submit" disabled={!active}
                  className="bg-ember text-cream text-sm px-3 py-2 rounded">Send</button>
        </form>
      </main>
    </div>
  );
}

import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { MultiSelect } from "@/components/MultiSelect";
import { ResourceTable } from "@/components/ResourceTable";
import { useEscape } from "@/hooks/useEscape";

type Crew = {
  id: string; name: string; process: "sequential" | "hierarchical";
  manager_model_id: string | null; agent_ids: string[]; task_order: string[]; memory_config: Record<string, unknown>;
};
type CrewIn = Omit<Crew, "id">;

const EMPTY: CrewIn = {
  name: "", process: "sequential", manager_model_id: null,
  agent_ids: [], task_order: [], memory_config: {},
};

export default function Crews() {
  const list = useList<Crew>("/api/crews", "crews");
  const agents = useList<{ id: string; name: string }>("/api/agents", "agents");
  const tasks = useList<{ id: string; name: string }>("/api/tasks", "tasks");
  const models = useList<{ id: string; name: string }>("/api/models", "models");
  const create = useCreate<Crew, CrewIn>("/api/crews", "crews");
  const update = useUpdate<Crew, CrewIn>("/api/crews", "crews");
  const del = useDelete("/api/crews", "crews");
  const [editing, setEditing] = useState<{ id: string | null; data: CrewIn } | null>(null);
  useEscape(() => setEditing(null), editing !== null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  function moveTask(idx: number, dir: -1 | 1) {
    if (!editing) return;
    const next = [...editing.data.task_order];
    const j = idx + dir;
    if (j < 0 || j >= next.length) return;
    [next[idx], next[j]] = [next[j], next[idx]];
    setEditing({ ...editing, data: { ...editing.data, task_order: next } });
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Crews</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ember text-cream text-sm px-3 py-1 rounded">+ Add crew</button>
      </div>
      <ResourceTable<Crew>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "process", header: "Process" },
          { key: "agent_ids", header: "Agents", render: (c) => `${c.agent_ids.length} agent(s)` },
          { key: "task_order", header: "Tasks", render: (c) => `${c.task_order.length} task(s)` },
        ]}
        onEdit={(c) => { const { id, ...rest } = c; setEditing({ id, data: rest }); }}
        onDelete={(c) => { if (confirm(`Delete ${c.name}?`)) del.mutate(c.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center overflow-auto">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[600px] space-y-3 my-8">
            <h3 className="font-medium">Crew</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.process}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, process: e.target.value as "sequential" | "hierarchical" }})}>
              <option value="sequential">sequential</option>
              <option value="hierarchical">hierarchical</option>
            </select>
            {editing.data.process === "hierarchical" && (
              <select className="w-full border border-line rounded px-3 py-2 text-sm" required
                      value={editing.data.manager_model_id ?? ""}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, manager_model_id: e.target.value || null }})}>
                <option value="">(select manager model)</option>
                {models.data?.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            )}
            <div>
              <div className="text-xs text-muted mb-1">Agents</div>
              <MultiSelect options={(agents.data ?? []).map(a => ({ id: a.id, label: a.name }))}
                           selected={editing.data.agent_ids}
                           onChange={(next) => setEditing({ ...editing, data: { ...editing.data, agent_ids: next }})}/>
            </div>
            <div>
              <div className="text-xs text-muted mb-1">Tasks (in order)</div>
              <div className="border border-line rounded p-2 space-y-1 max-h-40 overflow-auto">
                {editing.data.task_order.map((tid, i) => {
                  const t = tasks.data?.find(x => x.id === tid);
                  return (
                    <div key={tid} className="flex items-center gap-2 text-sm">
                      <span className="flex-1">{t?.name ?? tid}</span>
                      <button type="button" onClick={() => moveTask(i, -1)} className="text-muted">â†‘</button>
                      <button type="button" onClick={() => moveTask(i, +1)} className="text-muted">â†“</button>
                      <button type="button" onClick={() => setEditing({ ...editing, data: { ...editing.data, task_order: editing.data.task_order.filter(x => x !== tid) }})}
                              className="text-hitl-fg">Ã—</button>
                    </div>
                  );
                })}
              </div>
              <select className="w-full border border-line rounded px-2 py-1 text-sm mt-1"
                      value=""
                      onChange={(e) => { if (e.target.value) setEditing({ ...editing, data: { ...editing.data, task_order: [...editing.data.task_order, e.target.value] }}); }}>
                <option value="">+ Add task…</option>
                {tasks.data?.filter(t => !editing.data.task_order.includes(t.id))
                  .map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
              </select>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="text-muted text-sm">Cancel</button>
              <button type="submit" className="bg-ember text-cream text-sm px-3 py-1 rounded">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

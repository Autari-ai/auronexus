import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { MultiSelect } from "@/components/MultiSelect";
import { ResourceTable } from "@/components/ResourceTable";
import { useEscape } from "@/hooks/useEscape";

type Schedule = { kind: "manual"|"cron"|"interval"|"on_event"; cron_expr: string|null; interval_sec: number|null; event_name: string|null };
type Oversight = { mode: "HITL"|"HOTL"|"HOOTL"; checkpoint_label: string; rationale: string; auto_approve_after_sec: number|null };
type Task = {
  id: string; name: string; description: string; expected_output: string; agent_id: string;
  required_ability_ids: string[]; tool_override_ids: string[]; context_task_ids: string[];
  async_execution: boolean; schedule: Schedule; oversight: Oversight;
};
type TaskIn = Omit<Task, "id">;

const EMPTY: TaskIn = {
  name: "", description: "", expected_output: "", agent_id: "",
  required_ability_ids: [], tool_override_ids: [], context_task_ids: [],
  async_execution: false,
  schedule: { kind: "manual", cron_expr: null, interval_sec: null, event_name: null },
  oversight: { mode: "HOOTL", checkpoint_label: "", rationale: "", auto_approve_after_sec: null },
};

type Agent = { id: string; name: string; abilities: { ability_id: string }[] };
type Ability = { id: string; name: string };
type Tool = { id: string; name: string };

export default function Tasks() {
  const list = useList<Task>("/api/tasks", "tasks");
  const agents = useList<Agent>("/api/agents", "agents");
  const abilities = useList<Ability>("/api/abilities", "abilities");
  const tools = useList<Tool>("/api/tools", "tools");
  const create = useCreate<Task, TaskIn>("/api/tasks", "tasks");
  const update = useUpdate<Task, TaskIn>("/api/tasks", "tasks");
  const del = useDelete("/api/tasks", "tasks");
  const [editing, setEditing] = useState<{ id: string | null; data: TaskIn } | null>(null);
  useEscape(() => setEditing(null), editing !== null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  const agent = agents.data?.find(a => a.id === editing?.data.agent_id);
  const eligibleAbilities = (abilities.data ?? []).filter(
    a => agent?.abilities.some(r => r.ability_id === a.id)
  );

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Tasks</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ember text-cream text-sm px-3 py-1 rounded">+ Add task</button>
      </div>
      <ResourceTable<Task>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "agent_id", header: "Agent",
            render: (t) => agents.data?.find(a => a.id === t.agent_id)?.name ?? "?" },
          { key: "schedule", header: "Schedule", render: (t) => `${t.schedule.kind}${t.schedule.cron_expr ? `: ${t.schedule.cron_expr}` : ""}` },
          { key: "oversight", header: "Oversight",
            render: (t) => <span className={`px-2 py-0.5 rounded text-xs bg-${t.oversight.mode.toLowerCase()}-bg text-${t.oversight.mode.toLowerCase()}-fg`}>{t.oversight.mode}</span> },
        ]}
        onEdit={(t) => { const { id, ...rest } = t; setEditing({ id, data: rest }); }}
        onDelete={(t) => { if (confirm(`Delete ${t.name}?`)) del.mutate(t.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center overflow-auto">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[720px] space-y-3 my-8">
            <h3 className="font-medium">Task</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Description" rows={3} required
                      value={editing.data.description}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, description: e.target.value }})}/>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Expected output" rows={2}
                      value={editing.data.expected_output}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, expected_output: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" required
                    value={editing.data.agent_id}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, agent_id: e.target.value, required_ability_ids: [] }})}>
              <option value="">(select agent)</option>
              {agents.data?.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="text-xs text-muted mb-1">Required abilities (subset of agent's)</div>
                <MultiSelect
                  options={eligibleAbilities.map(a => ({ id: a.id, label: a.name }))}
                  selected={editing.data.required_ability_ids}
                  onChange={(next) => setEditing({ ...editing, data: { ...editing.data, required_ability_ids: next }})}
                />
              </div>
              <div>
                <div className="text-xs text-muted mb-1">Tools override (optional)</div>
                <MultiSelect
                  options={(tools.data ?? []).map(t => ({ id: t.id, label: t.name }))}
                  selected={editing.data.tool_override_ids}
                  onChange={(next) => setEditing({ ...editing, data: { ...editing.data, tool_override_ids: next }})}
                />
              </div>
            </div>
            <fieldset className="border border-line rounded p-3 space-y-2">
              <legend className="text-xs text-muted px-1">Schedule</legend>
              <select className="w-full border border-line rounded px-2 py-1 text-sm"
                      value={editing.data.schedule.kind}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, schedule: { ...editing.data.schedule, kind: e.target.value as Schedule["kind"] }}})}>
                <option value="manual">manual</option>
                <option value="cron">cron</option>
                <option value="interval">interval</option>
                <option value="on_event">on_event</option>
              </select>
              {editing.data.schedule.kind === "cron" && (
                <input className="w-full border border-line rounded px-2 py-1 text-sm font-mono" placeholder="0 9 * * 1"
                       value={editing.data.schedule.cron_expr ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, schedule: { ...editing.data.schedule, cron_expr: e.target.value }}})}/>
              )}
              {editing.data.schedule.kind === "interval" && (
                <input type="number" className="w-full border border-line rounded px-2 py-1 text-sm" placeholder="interval seconds"
                       value={editing.data.schedule.interval_sec ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, schedule: { ...editing.data.schedule, interval_sec: Number(e.target.value) }}})}/>
              )}
              {editing.data.schedule.kind === "on_event" && (
                <input className="w-full border border-line rounded px-2 py-1 text-sm" placeholder="event name"
                       value={editing.data.schedule.event_name ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, schedule: { ...editing.data.schedule, event_name: e.target.value }}})}/>
              )}
            </fieldset>
            <fieldset className="border border-line rounded p-3 space-y-2">
              <legend className="text-xs text-muted px-1">Oversight</legend>
              <select className="w-full border border-line rounded px-2 py-1 text-sm"
                      value={editing.data.oversight.mode}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, oversight: { ...editing.data.oversight, mode: e.target.value as Oversight["mode"] }}})}>
                <option value="HOOTL">HOOTL (no gate)</option>
                <option value="HOTL">HOTL (post-run review)</option>
                <option value="HITL">HITL (pause for approval)</option>
              </select>
              <input className="w-full border border-line rounded px-2 py-1 text-sm" placeholder="Checkpoint label (e.g. before publish)"
                     value={editing.data.oversight.checkpoint_label}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, oversight: { ...editing.data.oversight, checkpoint_label: e.target.value }}})}/>
              <textarea className="w-full border border-line rounded px-2 py-1 text-sm" rows={2} placeholder="Rationale"
                        value={editing.data.oversight.rationale}
                        onChange={(e) => setEditing({ ...editing, data: { ...editing.data, oversight: { ...editing.data.oversight, rationale: e.target.value }}})}/>
              {editing.data.oversight.mode === "HOTL" && (
                <input type="number" className="w-full border border-line rounded px-2 py-1 text-sm" placeholder="auto_approve_after_sec"
                       value={editing.data.oversight.auto_approve_after_sec ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, oversight: { ...editing.data.oversight, auto_approve_after_sec: Number(e.target.value) }}})}/>
              )}
            </fieldset>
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

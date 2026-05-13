import { useId, useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { AbilityPicker, AbilityRef } from "@/components/AbilityPicker";
import { MultiSelect } from "@/components/MultiSelect";
import { ResourceTable } from "@/components/ResourceTable";
import { useEscape } from "@/hooks/useEscape";

type Agent = {
  id: string; name: string; role: string; goal: string; backstory: string;
  primary_model_id: string; allow_delegation: boolean; memory_enabled: boolean;
  abilities: AbilityRef[]; tool_ids: string[]; mcp_server_ids: string[]; a2a_endpoint_ids: string[];
};
type AgentIn = Omit<Agent, "id">;

const EMPTY: AgentIn = {
  name: "", role: "", goal: "", backstory: "", primary_model_id: "",
  allow_delegation: false, memory_enabled: true,
  abilities: [], tool_ids: [], mcp_server_ids: [], a2a_endpoint_ids: [],
};

export default function Agents() {
  const list = useList<Agent>("/api/agents", "agents");
  const models = useList<{ id: string; name: string; supports: Record<string, boolean> }>("/api/models", "models");
  const abilities = useList<{ id: string; name: string; kind: string }>("/api/abilities", "abilities");
  const tools = useList<{ id: string; name: string }>("/api/tools", "tools");
  const mcps = useList<{ id: string; name: string }>("/api/mcp_servers", "mcp_servers");
  const a2as = useList<{ id: string; name: string }>("/api/a2a_endpoints", "a2a_endpoints");
  const create = useCreate<Agent, AgentIn>("/api/agents", "agents");
  const update = useUpdate<Agent, AgentIn>("/api/agents", "agents");
  const del = useDelete("/api/agents", "agents");
  const [editing, setEditing] = useState<{ id: string | null; data: AgentIn } | null>(null);
  const cbBaseId = useId();
  useEscape(() => setEditing(null), editing !== null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Agents</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ember text-cream text-sm px-3 py-1 rounded">+ Add agent</button>
      </div>
      <ResourceTable<Agent>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "role", header: "Role" },
          { key: "abilities", header: "Abilities",
            render: (a) => a.abilities.map(r => abilities.data?.find(x => x.id === r.ability_id)?.name).filter(Boolean).join(", ") },
          { key: "primary_model_id", header: "Primary model",
            render: (a) => models.data?.find(m => m.id === a.primary_model_id)?.name ?? "—" },
        ]}
        onEdit={(a) => { const { id, ...rest } = a; setEditing({ id, data: rest }); }}
        onDelete={(a) => { if (confirm(`Delete ${a.name}?`)) del.mutate(a.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center overflow-auto">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[720px] space-y-3 my-8">
            <h3 className="font-medium">Agent</h3>
            <div className="grid grid-cols-2 gap-2">
              <input className="border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                     value={editing.data.name}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
              <input className="border border-line rounded px-3 py-2 text-sm" placeholder="Role" required
                     value={editing.data.role}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, role: e.target.value }})}/>
            </div>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Goal" rows={2} required
                      value={editing.data.goal}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, goal: e.target.value }})}/>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Backstory" rows={2}
                      value={editing.data.backstory}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, backstory: e.target.value }})}/>
            <div>
              <div className="text-xs text-muted mb-1">Primary (orchestrating) model</div>
              <select className="w-full border border-line rounded px-3 py-2 text-sm" required
                      value={editing.data.primary_model_id}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, primary_model_id: e.target.value }})}>
                <option value="">(select)</option>
                {models.data?.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            </div>
            <div>
              <div className="text-xs text-muted mb-1">Abilities (each can override its model)</div>
              <AbilityPicker
                abilities={abilities.data ?? []}
                models={models.data ?? []}
                value={editing.data.abilities}
                onChange={(next) => setEditing({ ...editing, data: { ...editing.data, abilities: next }})}
              />
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <div className="text-xs text-muted mb-1">Tools</div>
                <MultiSelect options={(tools.data ?? []).map(t => ({ id: t.id, label: t.name }))}
                             selected={editing.data.tool_ids}
                             onChange={(next) => setEditing({ ...editing, data: { ...editing.data, tool_ids: next }})}/>
              </div>
              <div>
                <div className="text-xs text-muted mb-1">MCP Servers</div>
                <MultiSelect options={(mcps.data ?? []).map(m => ({ id: m.id, label: m.name }))}
                             selected={editing.data.mcp_server_ids}
                             onChange={(next) => setEditing({ ...editing, data: { ...editing.data, mcp_server_ids: next }})}/>
              </div>
              <div>
                <div className="text-xs text-muted mb-1">A2A endpoints</div>
                <MultiSelect options={(a2as.data ?? []).map(a => ({ id: a.id, label: a.name }))}
                             selected={editing.data.a2a_endpoint_ids}
                             onChange={(next) => setEditing({ ...editing, data: { ...editing.data, a2a_endpoint_ids: next }})}/>
              </div>
            </div>
            <div className="flex gap-4 text-sm">
              <div className="flex items-center gap-2">
                <input id={`${cbBaseId}-allow_delegation`} type="checkbox" checked={editing.data.allow_delegation}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, allow_delegation: e.target.checked }})}/>
                <label htmlFor={`${cbBaseId}-allow_delegation`}>allow_delegation</label>
              </div>
              <div className="flex items-center gap-2">
                <input id={`${cbBaseId}-memory_enabled`} type="checkbox" checked={editing.data.memory_enabled}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, memory_enabled: e.target.checked }})}/>
                <label htmlFor={`${cbBaseId}-memory_enabled`}>memory_enabled</label>
              </div>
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

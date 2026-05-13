import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";
import { useEscape } from "@/hooks/useEscape";

type A2A = {
  id: string; name: string; direction: "client" | "server";
  agent_card_url: string | null; public_url: string | null;
  timeout_sec: number; max_turns: number; auth_ref: string | null;
};
type A2AIn = Omit<A2A, "id">;

const EMPTY: A2AIn = {
  name: "", direction: "client", agent_card_url: "", public_url: null,
  timeout_sec: 120, max_turns: 10, auth_ref: null,
};

export default function A2AEndpoints() {
  const list = useList<A2A>("/api/a2a_endpoints", "a2a_endpoints");
  const create = useCreate<A2A, A2AIn>("/api/a2a_endpoints", "a2a_endpoints");
  const update = useUpdate<A2A, A2AIn>("/api/a2a_endpoints", "a2a_endpoints");
  const del = useDelete("/api/a2a_endpoints", "a2a_endpoints");
  const [editing, setEditing] = useState<{ id: string | null; data: A2AIn } | null>(null);
  useEscape(() => setEditing(null), editing !== null);

  async function save() {
    if (!editing) return;
    const payload = { ...editing.data };
    if (payload.direction === "client") payload.public_url = null;
    if (payload.direction === "server") payload.agent_card_url = null;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload });
    else await create.mutateAsync(payload);
    setEditing(null);
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">A2A Endpoints</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ember text-cream text-sm px-3 py-1 rounded">+ Add endpoint</button>
      </div>
      <ResourceTable<A2A>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "direction", header: "Direction" },
          { key: "url", header: "URL", render: (e) => e.agent_card_url ?? e.public_url ?? "—" },
        ]}
        onEdit={(e) => { const { id, ...rest } = e; setEditing({ id, data: rest }); }}
        onDelete={(e) => { if (confirm(`Delete ${e.name}?`)) del.mutate(e.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[480px] space-y-3">
            <h3 className="font-medium">A2A Endpoint</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.direction}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, direction: e.target.value as "client" | "server" }})}>
              <option value="client">client (outbound)</option>
              <option value="server">server (inbound, v2)</option>
            </select>
            {editing.data.direction === "client" ? (
              <input className="w-full border border-line rounded px-3 py-2 text-sm"
                     placeholder="agent-card URL (https://other/.well-known/agent-card.json)" required
                     value={editing.data.agent_card_url ?? ""}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, agent_card_url: e.target.value }})}/>
            ) : (
              <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="public URL" required
                     value={editing.data.public_url ?? ""}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, public_url: e.target.value }})}/>
            )}
            <div className="grid grid-cols-2 gap-2">
              <label className="text-sm">timeout_sec
                <input type="number" className="w-full border border-line rounded px-3 py-2 text-sm"
                       value={editing.data.timeout_sec}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, timeout_sec: Number(e.target.value) }})}/>
              </label>
              <label className="text-sm">max_turns
                <input type="number" className="w-full border border-line rounded px-3 py-2 text-sm"
                       value={editing.data.max_turns}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, max_turns: Number(e.target.value) }})}/>
              </label>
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

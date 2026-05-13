import { useState } from "react";

import { api } from "@/api/client";
import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";
import { useEscape } from "@/hooks/useEscape";

type MCPServer = {
  id: string; name: string; transport: "stdio" | "sse" | "streamable_http";
  command: string | null; args: string[] | null; env: Record<string, string> | null;
  url: string | null; headers: Record<string, string> | null; auth_ref: string | null;
  enabled: boolean; last_health_check: string | null; available_tools: string[];
};
type MCPServerIn = Omit<MCPServer, "id" | "last_health_check" | "available_tools">;

const EMPTY: MCPServerIn = {
  name: "", transport: "stdio", command: "", args: [], env: {},
  url: null, headers: null, auth_ref: null, enabled: true,
};

export default function MCPServers() {
  const list = useList<MCPServer>("/api/mcp_servers", "mcp_servers");
  const create = useCreate<MCPServer, MCPServerIn>("/api/mcp_servers", "mcp_servers");
  const update = useUpdate<MCPServer, MCPServerIn>("/api/mcp_servers", "mcp_servers");
  const del = useDelete("/api/mcp_servers", "mcp_servers");
  const [editing, setEditing] = useState<{ id: string | null; data: MCPServerIn } | null>(null);
  const [probing, setProbing] = useState<string | null>(null);
  useEscape(() => setEditing(null), editing !== null);

  async function probe(id: string) {
    setProbing(id);
    try {
      const res = await api.post<{ tools: string[] }>(`/api/mcp_servers/${id}/probe`, {});
      alert(`Tools: ${res.tools.join(", ") || "(none)"}`);
      list.refetch();
    } catch (e) { alert(`Probe failed: ${e instanceof Error ? e.message : e}`); }
    finally { setProbing(null); }
  }

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">MCP Servers</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ember text-cream text-sm px-3 py-1 rounded">+ Add server</button>
      </div>
      <ResourceTable<MCPServer>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "transport", header: "Transport" },
          { key: "available_tools", header: "Tools",
            render: (s) => s.available_tools.length ? s.available_tools.join(", ") : "(probe to discover)" },
          { key: "actions", header: "",
            render: (s) => (
              <button onClick={() => probe(s.id)} disabled={probing === s.id}
                      className="text-sm text-blue-700 hover:underline">
                {probing === s.id ? "Probing…" : "Probe"}
              </button>
            )},
        ]}
        onEdit={(s) => { const { id, last_health_check, available_tools, ...rest } = s; setEditing({ id, data: rest }); }}
        onDelete={(s) => { if (confirm(`Delete ${s.name}?`)) del.mutate(s.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[560px] space-y-3">
            <h3 className="font-medium">MCP Server</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.transport}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, transport: e.target.value as MCPServerIn["transport"] }})}>
              <option value="stdio">stdio</option>
              <option value="sse">sse</option>
              <option value="streamable_http">streamable_http</option>
            </select>
            {editing.data.transport === "stdio" ? (
              <>
                <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="command (e.g. python)"
                       value={editing.data.command ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, command: e.target.value }})}/>
                <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="args (comma separated)"
                       value={(editing.data.args ?? []).join(",")}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, args: e.target.value.split(",").filter(Boolean) }})}/>
              </>
            ) : (
              <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="url"
                     value={editing.data.url ?? ""}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, url: e.target.value || null }})}/>
            )}
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={editing.data.enabled}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, enabled: e.target.checked }})}/>
              enabled
            </label>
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

import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";
import { useEscape } from "@/hooks/useEscape";

type Tool = {
  id: string; name: string; kind: "builtin_crewai" | "python_callable" | "mcp_tool_ref";
  mcp_server_id: string | null; mcp_tool_name: string | null; config: Record<string, unknown>;
};
type ToolIn = Omit<Tool, "id">;
type MCPServer = { id: string; name: string; available_tools: string[] };

const EMPTY: ToolIn = { name: "", kind: "builtin_crewai",
                        mcp_server_id: null, mcp_tool_name: null, config: {} };

export default function Tools() {
  const list = useList<Tool>("/api/tools", "tools");
  const mcps = useList<MCPServer>("/api/mcp_servers", "mcp_servers");
  const create = useCreate<Tool, ToolIn>("/api/tools", "tools");
  const update = useUpdate<Tool, ToolIn>("/api/tools", "tools");
  const del = useDelete("/api/tools", "tools");
  const [editing, setEditing] = useState<{ id: string | null; data: ToolIn } | null>(null);
  useEscape(() => setEditing(null), editing !== null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  const selectedMCP = mcps.data?.find(m => m.id === editing?.data.mcp_server_id);

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Tools</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ember text-cream text-sm px-3 py-1 rounded">+ Add tool</button>
      </div>
      <ResourceTable<Tool>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "kind", header: "Kind" },
          { key: "mcp_tool_name", header: "MCP tool",
            render: (t) => t.kind === "mcp_tool_ref"
              ? `${mcps.data?.find(m => m.id === t.mcp_server_id)?.name ?? "?"} / ${t.mcp_tool_name}`
              : "—" },
        ]}
        onEdit={(t) => { const { id, ...rest } = t; setEditing({ id, data: rest }); }}
        onDelete={(t) => { if (confirm(`Delete ${t.name}?`)) del.mutate(t.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[480px] space-y-3">
            <h3 className="font-medium">Tool</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.kind}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, kind: e.target.value as Tool["kind"] }})}>
              <option value="builtin_crewai">builtin_crewai</option>
              <option value="python_callable">python_callable</option>
              <option value="mcp_tool_ref">mcp_tool_ref</option>
            </select>
            {editing.data.kind === "mcp_tool_ref" && (
              <>
                <select className="w-full border border-line rounded px-3 py-2 text-sm"
                        value={editing.data.mcp_server_id ?? ""}
                        onChange={(e) => setEditing({ ...editing, data: { ...editing.data, mcp_server_id: e.target.value || null, mcp_tool_name: null }})}>
                  <option value="">(select MCP server)</option>
                  {mcps.data?.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
                </select>
                <select className="w-full border border-line rounded px-3 py-2 text-sm"
                        value={editing.data.mcp_tool_name ?? ""}
                        onChange={(e) => setEditing({ ...editing, data: { ...editing.data, mcp_tool_name: e.target.value || null }})}>
                  <option value="">(select tool)</option>
                  {selectedMCP?.available_tools.map(t => <option key={t} value={t}>{t}</option>)}
                </select>
              </>
            )}
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm font-mono"
                      placeholder='config JSON (e.g. {"timeout": 30})' rows={3}
                      value={JSON.stringify(editing.data.config)}
                      onChange={(e) => { try { setEditing({ ...editing, data: { ...editing.data, config: JSON.parse(e.target.value || "{}") }}); } catch { /* allow partial typing */ } }}/>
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

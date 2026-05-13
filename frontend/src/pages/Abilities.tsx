import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";
import { useEscape } from "@/hooks/useEscape";

type Ability = {
  id: string; name: string; kind: string; description: string;
  default_model_id: string | null; required_supports: Record<string, boolean>;
};
type AbilityIn = Omit<Ability, "id">;
type Model = { id: string; name: string };

const KINDS = ["writing","thinking","vision","listening","speaking","memorising","access","custom"];
const EMPTY: AbilityIn = { name: "", kind: "writing", description: "",
                           default_model_id: null, required_supports: {} };

export default function Abilities() {
  const list = useList<Ability>("/api/abilities", "abilities");
  const models = useList<Model>("/api/models", "models");
  const create = useCreate<Ability, AbilityIn>("/api/abilities", "abilities");
  const update = useUpdate<Ability, AbilityIn>("/api/abilities", "abilities");
  const del = useDelete("/api/abilities", "abilities");
  const [editing, setEditing] = useState<{ id: string | null; data: AbilityIn } | null>(null);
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
        <h2 className="text-xl font-medium">Abilities</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ember text-cream text-sm px-3 py-1 rounded">+ Add ability</button>
      </div>
      <ResourceTable<Ability>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "kind", header: "Kind" },
          { key: "default_model_id", header: "Default model",
            render: (a) => models.data?.find(m => m.id === a.default_model_id)?.name ?? "—" },
        ]}
        onEdit={(a) => { const { id, ...rest } = a; setEditing({ id, data: rest }); }}
        onDelete={(a) => { if (confirm(`Delete ${a.name}?`)) del.mutate(a.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[480px] space-y-3">
            <h3 className="font-medium">Ability</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.kind}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, kind: e.target.value }})}>
              {KINDS.map(k => <option key={k} value={k}>{k}</option>)}
            </select>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Description"
                      value={editing.data.description}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, description: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm"
                    value={editing.data.default_model_id ?? ""}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, default_model_id: e.target.value || null }})}>
              <option value="">(no default model)</option>
              {models.data?.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select>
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

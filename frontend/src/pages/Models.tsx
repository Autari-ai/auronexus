import React, { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";
import { useEscape } from "@/hooks/useEscape";

type Model = {
  id: string; name: string; provider: string; model_id: string;
  base_url: string | null; api_key_ref: string | null;
  supports: { text: boolean; vision: boolean; audio_in: boolean; audio_out: boolean; tools: boolean };
};

type ModelIn = Omit<Model, "id">;

const EMPTY: ModelIn = {
  name: "", provider: "openai", model_id: "", base_url: null, api_key_ref: null,
  supports: { text: true, vision: false, audio_in: false, audio_out: false, tools: true },
};

export default function Models() {
  const list = useList<Model>("/api/models", "models");
  const create = useCreate<Model, ModelIn>("/api/models", "models");
  const update = useUpdate<Model, ModelIn>("/api/models", "models");
  const del = useDelete("/api/models", "models");
  const [editing, setEditing] = useState<{ id: string | null; data: ModelIn } | null>(null);
  useEscape(() => setEditing(null), editing !== null);

  function startCreate() { setEditing({ id: null, data: { ...EMPTY } }); }
  function startEdit(m: Model) {
    const { id: _id, ...rest } = m;
    setEditing({ id: m.id, data: rest });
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
        <h2 className="text-xl font-medium">Models</h2>
        <button onClick={startCreate} className="bg-ember text-cream text-sm px-3 py-1 rounded">+ Add model</button>
      </div>
      <ResourceTable<Model>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "provider", header: "Provider" },
          { key: "model_id", header: "Model ID" },
          { key: "supports", header: "Supports",
            render: (m) => Object.entries(m.supports).filter(([, v]) => v).map(([k]) => k).join(", ") },
        ]}
        onEdit={startEdit}
        onDelete={(m) => { if (confirm(`Delete ${m.name}?`)) del.mutate(m.id); }}
      />
      {editing && (
        <ModelForm
          data={editing.data}
          onCancel={() => setEditing(null)}
          onChange={(d) => setEditing({ ...editing, data: d })}
          onSave={save}
        />
      )}
    </div>
  );
}

function ModelForm({
  data, onCancel, onChange, onSave,
}: { data: ModelIn; onCancel: () => void; onChange: (d: ModelIn) => void; onSave: () => void }) {
  const baseId = React.useId();
  return (
    <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
      <form
        onSubmit={(e) => { e.preventDefault(); onSave(); }}
        className="bg-white p-6 rounded-xl border border-line w-[480px] space-y-3"
      >
        <h3 className="font-medium">Model</h3>
        <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name"
               value={data.name} onChange={(e) => onChange({ ...data, name: e.target.value })} required />
        <select className="w-full border border-line rounded px-3 py-2 text-sm" value={data.provider}
                onChange={(e) => onChange({ ...data, provider: e.target.value })}>
          {["openai", "anthropic", "google", "ollama", "groq", "local", "custom"].map(p => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
        <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Model ID (e.g. gpt-4o)"
               value={data.model_id} onChange={(e) => onChange({ ...data, model_id: e.target.value })} required />
        <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Base URL (optional)"
               value={data.base_url ?? ""} onChange={(e) => onChange({ ...data, base_url: e.target.value || null })} />
        <div className="grid grid-cols-3 gap-2 text-sm">
          {(["text","vision","audio_in","audio_out","tools"] as const).map((k) => {
            const id = `${baseId}-${k}`;
            return (
              <div key={k} className="flex items-center gap-2">
                <input id={id} type="checkbox" checked={data.supports[k]}
                       onChange={(e) => onChange({ ...data, supports: { ...data.supports, [k]: e.target.checked } })} />
                <label htmlFor={id}>{k}</label>
              </div>
            );
          })}
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={onCancel} className="text-muted text-sm">Cancel</button>
          <button type="submit" className="bg-ember text-cream text-sm px-3 py-1 rounded">Save</button>
        </div>
      </form>
    </div>
  );
}

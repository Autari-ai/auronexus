type Ability = { id: string; name: string; kind: string };
type Model = { id: string; name: string; supports: Record<string, boolean> };
export type AbilityRef = { ability_id: string; model_override_id: string | null };

export function AbilityPicker({
  abilities, models, value, onChange,
}: {
  abilities: Ability[]; models: Model[];
  value: AbilityRef[]; onChange: (next: AbilityRef[]) => void;
}) {
  function toggle(ability_id: string) {
    const exists = value.find(v => v.ability_id === ability_id);
    if (exists) onChange(value.filter(v => v.ability_id !== ability_id));
    else onChange([...value, { ability_id, model_override_id: null }]);
  }
  function setOverride(ability_id: string, model_override_id: string | null) {
    onChange(value.map(v => v.ability_id === ability_id ? { ...v, model_override_id } : v));
  }

  return (
    <div className="border border-line rounded p-2 space-y-1 max-h-60 overflow-auto">
      {abilities.map(a => {
        const ref = value.find(v => v.ability_id === a.id);
        const eligible = a.kind === "vision"
          ? models.filter(m => m.supports.vision)
          : a.kind === "listening" ? models.filter(m => m.supports.audio_in)
          : a.kind === "speaking"  ? models.filter(m => m.supports.audio_out)
          : models;
        return (
          <div key={a.id} className="flex items-center gap-2 text-sm">
            <input id={`ap-${a.id}`} type="checkbox" checked={!!ref} onChange={() => toggle(a.id)} />
            <label htmlFor={`ap-${a.id}`} className="w-24 cursor-pointer">{a.name}</label>
            <span className="text-muted text-xs w-20">{a.kind}</span>
            {ref && (
              <select className="flex-1 border border-line rounded px-2 py-1 text-xs"
                      value={ref.model_override_id ?? ""}
                      onChange={(e) => setOverride(a.id, e.target.value || null)}>
                <option value="">(use default)</option>
                {eligible.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            )}
          </div>
        );
      })}
    </div>
  );
}

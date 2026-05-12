type Option = { id: string; label: string };

export function MultiSelect({
  options, selected, onChange,
}: { options: Option[]; selected: string[]; onChange: (next: string[]) => void }) {
  function toggle(id: string) {
    onChange(selected.includes(id) ? selected.filter(x => x !== id) : [...selected, id]);
  }
  return (
    <div className="border border-line rounded p-2 max-h-40 overflow-auto">
      {options.length === 0 && <div className="text-sm text-muted px-2 py-1">(no options)</div>}
      {options.map(o => (
        <label key={o.id} className="flex items-center gap-2 px-2 py-1 hover:bg-canvas rounded text-sm cursor-pointer">
          <input type="checkbox" checked={selected.includes(o.id)} onChange={() => toggle(o.id)}/>
          {o.label}
        </label>
      ))}
    </div>
  );
}

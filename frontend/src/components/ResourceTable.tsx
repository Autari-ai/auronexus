import clsx from "clsx";

export type Column<T> = { key: keyof T | string; header: string; render?: (row: T) => React.ReactNode };

export function ResourceTable<T extends { id: string }>({
  rows, columns, onEdit, onDelete,
}: {
  rows: T[];
  columns: Column<T>[];
  onEdit: (row: T) => void;
  onDelete: (row: T) => void;
}) {
  return (
    <table className="w-full text-sm border border-line bg-white rounded">
      <thead className="bg-canvas">
        <tr>
          {columns.map((c) => (
            <th key={String(c.key)} className="text-left px-3 py-2 font-medium">{c.header}</th>
          ))}
          <th className="px-3 py-2 w-32"></th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.id} className={clsx("border-t border-line hover:bg-canvas/50")}>
            {columns.map((c) => (
              <td key={String(c.key)} className="px-3 py-2">
                {c.render ? c.render(row) : String((row as Record<string, unknown>)[c.key as string] ?? "")}
              </td>
            ))}
            <td className="px-3 py-2 text-right">
              <button onClick={() => onEdit(row)} className="text-ink hover:text-ember hover:underline mr-3">Edit</button>
              <button onClick={() => onDelete(row)} className="text-hitl-fg hover:underline">Delete</button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

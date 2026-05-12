import { useList } from "@/api/useResource";

type CalEvent = { task_id: string; task_name: string; fires_at: string };

export default function Calendar() {
  const events = useList<CalEvent>("/api/calendar/upcoming?days=7", "calendar");
  const byDay = new Map<string, CalEvent[]>();
  (events.data ?? []).forEach(e => {
    const day = e.fires_at.slice(0, 10);
    if (!byDay.has(day)) byDay.set(day, []);
    byDay.get(day)!.push(e);
  });
  return (
    <div className="space-y-4">
      <h2 className="text-xl font-medium">Calendar — next 7 days</h2>
      {[...byDay.entries()].map(([day, list]) => (
        <div key={day} className="border border-line bg-white rounded p-3">
          <h3 className="text-sm font-medium mb-2">{day}</h3>
          {list.map((e, i) => (
            <div key={i} className="text-xs flex justify-between py-1 border-b border-line">
              <span>{e.task_name}</span>
              <span className="text-muted font-mono">{e.fires_at.slice(11, 19)} UTC</span>
            </div>
          ))}
        </div>
      ))}
      {(events.data ?? []).length === 0 && <p className="text-muted">No scheduled fires in the next 7 days.</p>}
    </div>
  );
}

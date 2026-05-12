import { useEffect, useState } from "react";

export type RunEvent = { run_id: string; kind: string; payload: Record<string, unknown> };

export function useEventStream(runId: string | null): RunEvent[] {
  const [events, setEvents] = useState<RunEvent[]>([]);
  useEffect(() => {
    if (!runId) return;
    setEvents([]);
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${location.host}/ws/events?run_id=${runId}`);
    ws.onmessage = (e) => setEvents((prev) => [...prev, JSON.parse(e.data)]);
    return () => ws.close();
  }, [runId]);
  return events;
}

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./client";

export function useList<T>(path: string, key: string) {
  return useQuery({ queryKey: [key], queryFn: () => api.get<T[]>(path) });
}

export function useItem<T>(path: string, key: string, id: string | undefined) {
  return useQuery({
    queryKey: [key, id],
    queryFn: () => api.get<T>(`${path}/${id}`),
    enabled: !!id,
  });
}

export function useCreate<T, P>(path: string, key: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: P) => api.post<T>(path, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: [key] }),
  });
}

export function useUpdate<T, P>(path: string, key: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: P }) =>
      api.put<T>(`${path}/${id}`, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: [key] }),
  });
}

export function useDelete(path: string, key: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.del(`${path}/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: [key] }),
  });
}

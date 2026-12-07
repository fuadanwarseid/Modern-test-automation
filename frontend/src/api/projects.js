import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/apiClient.js";

export function useProjects() {
  return useQuery({ queryKey: ["projects"], queryFn: async () => (await api.get("/projects/")).data });
}

export function useProject(id) {
  return useQuery({ queryKey: ["project", id], queryFn: async () => (await api.get(`/projects/${id}/`)).data });
}

export function useProgressUpdates(id) {
  return useQuery({
    queryKey: ["progress", id],
    queryFn: async () => (await api.get("/projects/progress/", { params: { project: id } })).data,
  });
}

export function useRecordProgress(id) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (payload) => (await api.post(`/projects/${id}/record-progress/`, payload)).data,
    onSuccess: () => Promise.all([
      client.invalidateQueries({ queryKey: ["progress", id] }),
      client.invalidateQueries({ queryKey: ["project", id] }),
    ]),
  });
}

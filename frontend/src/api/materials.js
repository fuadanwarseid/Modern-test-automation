import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/apiClient.js";

export function useMaterials(params = {}) {
  return useQuery({
    queryKey: ["materials", params],
    queryFn: async () => (await api.get("/materials/", { params })).data,
  });
}

export function useCreateMaterial() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload) => (await api.post("/materials/", payload)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["materials"] }),
  });
}

export function useMovements(params = {}) {
  return useQuery({
    queryKey: ["movements", params],
    queryFn: async () => (await api.get("/materials/movements/", { params })).data,
  });
}

export function useCreateMovement() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload) => (await api.post("/materials/movements/", payload)).data,
    onSuccess: () => {
      // A movement changes stock balances, so refresh the catalogue too.
      qc.invalidateQueries({ queryKey: ["movements"] });
      qc.invalidateQueries({ queryKey: ["materials"] });
    },
  });
}

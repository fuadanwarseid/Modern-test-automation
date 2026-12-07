import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/apiClient.js";

export function useExpenses(params = {}) {
  return useQuery({
    queryKey: ["expenses", params],
    queryFn: async () => (await api.get("/budget/expenses/", { params })).data,
  });
}

export function useBudgetPlans(params = {}) {
  return useQuery({
    queryKey: ["budget-plans", params],
    queryFn: async () => (await api.get("/budget/plans/", { params })).data,
  });
}

export function useCreateExpense() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (payload) => (await api.post("/budget/expenses/", payload)).data,
    onSuccess: () => Promise.all([
      client.invalidateQueries({ queryKey: ["expenses"] }),
      client.invalidateQueries({ queryKey: ["budget-plans"] }),
    ]),
  });
}

export function useApprovePlan(id) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async () => (await api.post(`/budget/plans/${id}/approve/`, {})).data,
    onSuccess: () => client.invalidateQueries({ queryKey: ["budget-plans"] }),
  });
}

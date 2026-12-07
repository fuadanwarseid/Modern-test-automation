import axios from "axios";

export const TOKEN_KEY = "wcpms-fixture-access";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:58000/api/v1",
  timeout: 15_000,
});

api.interceptors.request.use((request) => {
  const token = sessionStorage.getItem(TOKEN_KEY);
  if (token) request.headers.Authorization = `Bearer ${token}`;
  return request;
});

export function errorMessage(error, fallback) {
  return error?.response?.data?.error?.message || (!error?.response && error?.message) || fallback;
}

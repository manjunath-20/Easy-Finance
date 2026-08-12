import axios from "axios";

// The backend runs locally alongside the desktop app (Tauri sidecar) or,
// during development, via `uvicorn` on this same port. Override with
// VITE_API_URL if it's running somewhere else.
const baseURL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";

export const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("fl_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("fl_token");
      localStorage.removeItem("fl_user");
      if (!window.location.pathname.startsWith("/login")) {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export function apiErrorMessage(error, fallback = "Something went wrong.") {
  return error?.response?.data?.detail || error?.message || fallback;
}

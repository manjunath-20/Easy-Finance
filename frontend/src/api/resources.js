import { api } from "./client";

// ---- Auth ----
export const authApi = {
  login: (username, password) => api.post("/auth/login", { username, password }),
  bootstrap: (data) => api.post("/auth/bootstrap", data),
  me: () => api.get("/auth/me"),
};

// ---- Customers ----
export const customersApi = {
  list: (q, status) =>
    api.get("/customers", { params: { q: q || undefined, status_filter: status || undefined } }),
  get: (id) => api.get(`/customers/${id}`),
  create: (data) => api.post("/customers", data),
  update: (id, data) => api.put(`/customers/${id}`, data),
  remove: (id) => api.delete(`/customers/${id}`),
};

// ---- Loans ----
export const loansApi = {
  list: (customerId, status) =>
    api.get("/loans", { params: { customer_id: customerId || undefined, status_filter: status || undefined } }),
  get: (id) => api.get(`/loans/${id}`),
  balance: (id) => api.get(`/loans/${id}/balance`),
  create: (data) => api.post("/loans", data),
  update: (id, data) => api.put(`/loans/${id}`, data),
  cancel: (id, reason) => api.post(`/loans/${id}/cancel`, null, { params: { reason } }),
};

// ---- Payments ----
export const paymentsApi = {
  history: (loanId) => api.get(`/payments/loan/${loanId}`),
  create: (data) => api.post("/payments", data),
  reverse: (id, reason) => api.post(`/payments/${id}/reverse`, { reason }),
  receiptUrl: (id) => api.get(`/payments/${id}/receipt`, { responseType: "blob" }),
};

// ---- Dashboard ----
export const dashboardApi = {
  summary: () => api.get("/dashboard/summary"),
};

// ---- Audit log ----
export const eventsApi = {
  list: (params) => api.get("/events", { params }),
};

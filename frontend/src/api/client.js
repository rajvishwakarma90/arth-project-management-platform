/*
 * ONE configured Axios instance used by the whole app.
 *
 * Two "interceptors" (functions that run on every request / response):
 *
 *   request  -> adds  "Authorization: Bearer <token>"  automatically,
 *               so no page has to remember to do it.
 *   response -> if the API answers 401 (token expired / logged out),
 *               tell the AuthContext so it can log the user out.
 */
import axios from "axios";

const TOKEN_KEY = "arth_pm_token";

// "" = same origin. In dev, Vite forwards /api to the backend;
// in Docker, Nginx does. VITE_API_URL can override it if needed.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "",
  timeout: 15000,
});

// ---- token storage (localStorage can throw in private mode -> try/catch) ----
export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* ignore - the app still works for this tab */
  }
}

// ---- request interceptor: attach the token ----
api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ---- response interceptor: react to 401 ----
let onUnauthorized = () => {};
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler;
}

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginCall = error.config?.url?.includes("/api/auth/login");
    if (error.response?.status === 401 && !isLoginCall) {
      onUnauthorized();
    }
    return Promise.reject(error);
  }
);

export default api;

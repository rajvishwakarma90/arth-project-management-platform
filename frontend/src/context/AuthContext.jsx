/*
 * AuthContext - the logged-in user, available to EVERY component.
 *
 * "Context" is React's way to share data without passing it through
 * every component by hand. Any component can do:
 *
 *     const { user, login, logout } = useAuth();
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { getToken, setToken, setUnauthorizedHandler } from "../api/client";
import { authApi } from "../api/endpoints";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // true while we check a saved token on page load (avoid flashing the login page)
  const [checking, setChecking] = useState(Boolean(getToken()));

  // Forget everything locally (used by logout and by "token expired")
  const clearSession = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  // On first load: if a token is saved, ask the API who it belongs to.
  useEffect(() => {
    if (!getToken()) return;
    authApi
      .me()
      .then(setUser)
      .catch(clearSession) // token expired / invalid -> start logged out
      .finally(() => setChecking(false));
  }, [clearSession]);

  // When ANY request gets a 401, log out locally.
  useEffect(() => {
    setUnauthorizedHandler(clearSession);
  }, [clearSession]);

  const login = useCallback(async (email, password) => {
    const data = await authApi.login({ email, password });
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async (name, email, password) => {
    await authApi.register({ name, email, password });
    return login(email, password); // log in straight after registering
  }, [login]);

  const logout = useCallback(async () => {
    try {
      await authApi.logout(); // revoke the token on the server
    } catch {
      /* even if this fails, log out locally */
    }
    clearSession();
  }, [clearSession]);

  const value = useMemo(
    () => ({ user, checking, isLoggedIn: Boolean(user), login, register, logout }),
    [user, checking, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}

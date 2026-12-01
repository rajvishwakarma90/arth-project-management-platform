/*
 * Light / dark theme switch.
 * The choice is saved in localStorage; with no saved choice we follow the
 * operating system setting.
 */
import { useEffect, useState } from "react";

const KEY = "arth_pm_theme";

function systemTheme() {
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export default function useTheme() {
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem(KEY) || systemTheme();
    } catch {
      return systemTheme();
    }
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem(KEY, theme);
    } catch {
      /* ignore */
    }
  }, [theme]);

  return { theme, toggleTheme: () => setTheme((t) => (t === "dark" ? "light" : "dark")) };
}

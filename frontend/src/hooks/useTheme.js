/*
 * Theme preference with 3 choices:
 *   "light"  -> always light (white mode)
 *   "dark"   -> always dark  (black mode)
 *   "system" -> follow the operating system setting (DEFAULT), and switch
 *               automatically when the OS switches (e.g. at sunset)
 *
 * HOW: for light/dark we set <html data-theme="...">.
 *      For system we REMOVE the attribute, and the CSS rule
 *      @media (prefers-color-scheme: dark) { :root:not([data-theme]) {...} }
 *      takes over.
 * The choice is saved in localStorage so it survives a page reload.
 */
import { useEffect, useState } from "react";

const KEY = "arth_pm_theme";
export const THEME_OPTIONS = ["light", "dark", "system"];

function readSaved() {
  try {
    const saved = localStorage.getItem(KEY);
    return THEME_OPTIONS.includes(saved) ? saved : "system";
  } catch {
    return "system";
  }
}

export default function useTheme() {
  const [preference, setPreference] = useState(readSaved);

  useEffect(() => {
    const root = document.documentElement;
    if (preference === "system") root.removeAttribute("data-theme");
    else root.setAttribute("data-theme", preference);

    try {
      localStorage.setItem(KEY, preference);
    } catch {
      /* ignore - works for this tab anyway */
    }
  }, [preference]);

  return { preference, setPreference };
}

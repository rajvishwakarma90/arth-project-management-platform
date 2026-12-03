/*
 * How many notifications the user has NOT opened yet (the red badge).
 *
 * The number is refreshed:
 *   - when the app opens and every time the page (URL) changes
 *   - every 30 seconds (so new emails appear without a page reload)
 *   - right away when the Notifications page marks something as read:
 *     that page calls notifyUnreadChanged(), which fires a browser event
 *     this hook listens to. (A tiny "message" between two components that
 *     are far apart, without adding a new Context.)
 */
import { useCallback, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { notificationsApi } from "../api/endpoints";

const EVENT = "arth:unread-changed";
const REFRESH_MS = 30000;

export function notifyUnreadChanged() {
  window.dispatchEvent(new Event(EVENT));
}

export default function useUnreadCount() {
  const [count, setCount] = useState(0);
  const location = useLocation();

  const refresh = useCallback(async () => {
    try {
      const data = await notificationsApi.unreadCount();
      setCount(data.unread);
    } catch {
      // The badge is only a hint - if it fails, keep the last number quietly.
    }
  }, []);

  // on app open + on every page change
  useEffect(() => {
    refresh();
  }, [refresh, location.pathname]);

  // every 30 s + when the Notifications page says "something changed"
  useEffect(() => {
    const timer = setInterval(refresh, REFRESH_MS);
    window.addEventListener(EVENT, refresh);
    return () => {
      clearInterval(timer); // clean up when the component goes away
      window.removeEventListener(EVENT, refresh);
    };
  }, [refresh]);

  return count;
}

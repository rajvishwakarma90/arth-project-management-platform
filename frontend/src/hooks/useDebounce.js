/*
 * useDebounce - wait until the user STOPS typing before using a value.
 *
 * Without it, typing "website" in a search box would call the API 7 times
 * (w, we, web, ...). With a 400 ms debounce it calls the API once.
 */
import { useEffect, useState } from "react";

export default function useDebounce(value, delayMs = 400) {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer); // user typed again -> restart the timer
  }, [value, delayMs]);

  return debounced;
}

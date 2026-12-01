/*
 * useTaskList - shared logic for every page that shows a filtered,
 * paginated task list (Tasks page + Project details page).
 *
 *   const list = useTaskList(fetchFn, { assigned_to_me: true });
 *   list.filters / list.setFilter("status", "Todo") / list.result / list.reload()
 */
import { useCallback, useEffect, useState } from "react";
import { cleanParams, getErrorMessage } from "../utils/helpers";
import useDebounce from "./useDebounce";

const PAGE_SIZE = 10;

export default function useTaskList(fetchFn, initialFilters = {}) {
  const [filters, setFilters] = useState({
    search: "",
    status: "",
    priority: "",
    sort: "created_at:desc",
    ...initialFilters,
  });
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const debouncedSearch = useDebounce(filters.search);

  const reload = useCallback(async () => {
    setLoading(true);
    setError("");
    const [sort_by, order] = filters.sort.split(":");
    const { search: _ignored, sort: _alsoIgnored, ...otherFilters } = filters;
    try {
      const data = await fetchFn(
        cleanParams({ ...otherFilters, search: debouncedSearch, sort_by, order, page, limit: PAGE_SIZE })
      );
      setResult(data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
    // We list the filter fields one by one ON PURPOSE: using `filters.search`
    // here would call the API on every key press. Search uses the debounced value.
  }, [fetchFn, debouncedSearch, filters.status, filters.priority, filters.sort, filters.project_id, filters.assigned_to_me, page]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    reload();
  }, [reload]);

  // Changing any filter -> go back to page 1
  const setFilter = useCallback((field, value) => {
    setFilters((current) => ({ ...current, [field]: value }));
    setPage(1);
  }, []);

  const hasActiveFilters = Boolean(
    filters.search || filters.status || filters.priority || filters.project_id || filters.assigned_to_me
  );

  return { filters, setFilter, page, setPage, result, loading, error, reload, hasActiveFilters };
}

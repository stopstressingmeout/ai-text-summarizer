import { useCallback, useEffect, useState } from "react";
import {
  STORAGE_KEY,
  addToHistory,
  loadHistory,
  saveHistory,
} from "./history";
import type { HistoryEntry } from "./history";

export function useHistory() {
  const [entries, setEntries] = useState<HistoryEntry[]>(() => loadHistory());

  useEffect(() => {
    saveHistory(entries);
  }, [entries]);

  useEffect(() => {
    function handleStorage(event: StorageEvent) {
      if (event.key === null || event.key === STORAGE_KEY) {
        setEntries(loadHistory());
      }
    }

    window.addEventListener("storage", handleStorage);
    return () => window.removeEventListener("storage", handleStorage);
  }, []);

  const addEntry = useCallback((entry: HistoryEntry) => {
    setEntries((previous) => addToHistory(previous, entry));
  }, []);

  const removeEntry = useCallback((id: string) => {
    setEntries((previous) => previous.filter((entry) => entry.id !== id));
  }, []);

  const clearHistory = useCallback(() => setEntries([]), []);

  return { entries, addEntry, removeEntry, clearHistory };
}
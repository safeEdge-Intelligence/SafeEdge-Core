import { useCallback, useState } from "react";
import { createResourceItem, deleteResourceItem, updateResourceItem } from "../models/resources";

// Controller: create/update/delete for the handful of resources that support
// them, plus the saving/error state a form or delete button needs. Nothing
// here renders anything or touches fetch() directly.
export function useResourceMutations(resourceConfig) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const create = useCallback(
    async (payload) => {
      setSaving(true);
      setError(null);
      try {
        return await createResourceItem(resourceConfig, payload);
      } catch (err) {
        setError(err.message ?? "Failed to create");
        throw err;
      } finally {
        setSaving(false);
      }
    },
    [resourceConfig],
  );

  const update = useCallback(
    async (itemId, payload) => {
      setSaving(true);
      setError(null);
      try {
        return await updateResourceItem(resourceConfig, itemId, payload);
      } catch (err) {
        setError(err.message ?? "Failed to update");
        throw err;
      } finally {
        setSaving(false);
      }
    },
    [resourceConfig],
  );

  const remove = useCallback(
    async (itemId) => {
      setSaving(true);
      setError(null);
      try {
        await deleteResourceItem(resourceConfig, itemId);
      } catch (err) {
        setError(err.message ?? "Failed to delete");
        throw err;
      } finally {
        setSaving(false);
      }
    },
    [resourceConfig],
  );

  return { create, update, remove, saving, error };
}

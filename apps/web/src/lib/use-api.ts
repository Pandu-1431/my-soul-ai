"use client";

import { useEffect, useEffectEvent, useState } from "react";

import { ApiError } from "./api";

type State<T> = { data: T | undefined; error: string; loading: boolean; reload: () => void };
type Result<T> = { request: string; data?: T; error: string };

/**
 * Load data when the component mounts or `key` changes; `reload()` fetches again.
 * The previous data stays visible while a reload is in flight.
 */
export function useApi<T>(load: () => Promise<T>, key = ""): State<T> {
  const [version, setVersion] = useState(0);
  const request = `${key}#${version}`;
  const [result, setResult] = useState<Result<T>>({ request: "", error: "" });
  const run = useEffectEvent(load);

  useEffect(() => {
    let cancelled = false;
    run()
      .then((data) => !cancelled && setResult({ request, data, error: "" }))
      .catch(
        (err: unknown) =>
          !cancelled &&
          setResult((previous) => ({
            request,
            data: previous.data,
            error: err instanceof ApiError ? err.message : "Could not load data",
          })),
      );
    return () => {
      cancelled = true;
    };
  }, [request]);

  return {
    data: result.data,
    error: result.error,
    loading: result.request !== request,
    reload: () => setVersion((v) => v + 1),
  };
}

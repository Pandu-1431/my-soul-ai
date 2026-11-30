import { apiFetch } from "./api";

/** A record in a department workspace (mirrors app/depts/kit.py ItemOut). */
export type DeptItem<D = Record<string, unknown>> = {
  id: number;
  department_id: string;
  kind: string;
  title: string;
  body: string;
  data: D;
  status: string;
  due_at: string | null;
  created_at: string;
  updated_at: string;
};

export type NewItem<D> = {
  kind: string;
  title: string;
  body?: string;
  data?: D;
  status?: string;
  due_at?: string | null;
};

/** CRUD for /api/d/<department>/items, plus `call` for a department's own endpoints. */
export function deptApi(department: string) {
  const base = `/api/d/${department}`;
  return {
    list: <D>(query: { kind?: string; status?: string } = {}) => {
      const params = new URLSearchParams(Object.entries(query).filter(([, v]) => v) as [string, string][]);
      return apiFetch<DeptItem<D>[]>("GET", `${base}/items${params.size ? `?${params}` : ""}`);
    },
    create: <D>(item: NewItem<D>) => apiFetch<DeptItem<D>>("POST", `${base}/items`, item),
    update: <D>(id: number, changes: Partial<Omit<NewItem<D>, "kind">>) =>
      apiFetch<DeptItem<D>>("PATCH", `${base}/items/${id}`, changes),
    remove: (id: number) => apiFetch<void>("DELETE", `${base}/items/${id}`),
    call: <T>(method: "GET" | "POST" | "PATCH" | "DELETE", path: string, body?: unknown) =>
      apiFetch<T>(method, `${base}${path}`, body),
  };
}

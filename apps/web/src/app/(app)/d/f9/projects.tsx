"use client";

import { type DragEvent, type FormEvent, useState } from "react";

import { Button, Card, cx, Empty, ErrorText, Field, Input, inputClass, Spinner } from "@/components/ui";
import { api, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { type Column, COLUMN_LABELS, COLUMNS, label, neighbour, PROJECT_STATUSES, type ProjectStatus } from "./board";
import { inr } from "./money";
import {
  badge,
  type ClientItem,
  f9,
  message,
  type ProjectData,
  type ProjectItem,
  statusTone,
  type TaskData,
  type TaskItem,
} from "./types";

function NewProject({ clients, onCreated }: { clients: ClientItem[]; onCreated: (id: number) => void }) {
  const [title, setTitle] = useState("");
  const [clientId, setClientId] = useState("");
  const [status, setStatus] = useState<ProjectStatus>("lead");
  const [budget, setBudget] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await f9.create<ProjectData>({
        kind: "project",
        title,
        data: { client_id: Number(clientId), status, budget: budget.trim() || null },
      });
      setTitle("");
      setBudget("");
      onCreated(created.id);
    } catch (err) {
      setError(message(err, "Could not create the project"));
    } finally {
      setBusy(false);
    }
  }

  if (clients.length === 0) return <Empty>Add a client first; every project belongs to one.</Empty>;
  return (
    <form onSubmit={save} className="flex flex-col gap-3">
      <Field label="Project name">
        <Input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Website redesign" />
      </Field>
      <Field label="Client">
        <select required className={inputClass} value={clientId} onChange={(e) => setClientId(e.target.value)}>
          <option value="">Choose a client…</option>
          {clients.map((c) => (
            <option key={c.id} value={c.id}>
              {c.title}
            </option>
          ))}
        </select>
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Status">
          <select className={inputClass} value={status} onChange={(e) => setStatus(e.target.value as ProjectStatus)}>
            {PROJECT_STATUSES.map((s) => (
              <option key={s} value={s}>
                {label(s)}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Budget ₹ (optional)">
          <Input inputMode="decimal" pattern="\d+(\.\d{1,2})?" value={budget} onChange={(e) => setBudget(e.target.value)} placeholder="50000" />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <Button type="submit" disabled={busy}>
        {busy ? "Creating…" : "Create project"}
      </Button>
    </form>
  );
}

function BoardView({ project, onChanged }: { project: ProjectItem; onChanged: () => void }) {
  const board = useApi(
    () => unwrap(api.GET("/api/d/f9/projects/{project_id}/board", { params: { path: { project_id: project.id } } })),
    String(project.id),
  );
  const [newTask, setNewTask] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [dragOver, setDragOver] = useState<Column | null>(null);

  async function run(action: () => Promise<unknown>, fallback: string) {
    setBusy(true);
    setError("");
    try {
      await action();
      board.reload();
    } catch (err) {
      setError(message(err, fallback));
    } finally {
      setBusy(false);
    }
  }

  const move = (task: TaskItem, column: Column) =>
    run(() => f9.update<Partial<TaskData>>(task.id, { data: { column } }), "Could not move the task");

  async function addTask(event: FormEvent) {
    event.preventDefault();
    const title = newTask.trim();
    if (!title) return;
    await run(async () => {
      await f9.create<TaskData>({ kind: "task", title, data: { project_id: project.id, column: "todo" } });
      setNewTask("");
    }, "Could not add the task");
  }

  async function setStatus(status: ProjectStatus) {
    setError("");
    try {
      await f9.update<Partial<ProjectData>>(project.id, { data: { status } });
      onChanged();
    } catch (err) {
      setError(message(err, "Could not change the status"));
    }
  }

  async function removeProject() {
    if (!window.confirm(`Delete project "${project.title}"?`)) return;
    setError("");
    try {
      await f9.remove(project.id);
      onChanged();
    } catch (err) {
      setError(message(err, "Could not delete the project"));
    }
  }

  function onDrop(event: DragEvent, column: Column) {
    event.preventDefault();
    setDragOver(null);
    const id = Number(event.dataTransfer.getData("text/plain"));
    const task = COLUMNS.flatMap((c) => (board.data?.[c] ?? []) as TaskItem[]).find((t) => t.id === id);
    if (task && task.data.column !== column) void move(task, column);
  }

  return (
    <Card
      title={project.title}
      action={
        <div className="flex items-center gap-2">
          <select
            aria-label="Project status"
            className={cx(inputClass, "w-auto py-1")}
            value={project.data.status}
            onChange={(e) => void setStatus(e.target.value as ProjectStatus)}
          >
            {PROJECT_STATUSES.map((s) => (
              <option key={s} value={s}>
                {label(s)}
              </option>
            ))}
          </select>
          <Button variant="danger" className="px-2 py-1" onClick={() => void removeProject()}>
            Delete
          </Button>
        </div>
      }
    >
      <p className="mb-3 text-xs text-muted">
        {board.data?.client ? `Client: ${board.data.client.title}` : ""}
        {project.data.budget !== null && ` · Budget ${inr(project.data.budget)}`}
      </p>
      <form onSubmit={addTask} className="mb-3 flex gap-2">
        <Input aria-label="New task" maxLength={300} placeholder="Add a task to To do…" value={newTask} onChange={(e) => setNewTask(e.target.value)} />
        <Button type="submit" disabled={busy || !newTask.trim()}>
          Add
        </Button>
      </form>
      <ErrorText>{error || board.error}</ErrorText>
      {board.loading && !board.data && <Spinner label="Loading board" />}
      {board.data && (
        <div className="grid gap-3 sm:grid-cols-3">
          {COLUMNS.map((column) => {
            const tasks = board.data![column] as TaskItem[];
            return (
              <div
                key={column}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragOver(column);
                }}
                onDragLeave={() => setDragOver(null)}
                onDrop={(e) => onDrop(e, column)}
                className={cx(
                  "min-h-24 rounded-lg bg-background p-2",
                  dragOver === column && "ring-2 ring-accent/40",
                )}
              >
                <div className="mb-2 flex items-center justify-between px-1 text-xs font-semibold text-muted">
                  <span>{COLUMN_LABELS[column]}</span>
                  <span className="tabular-nums">{tasks.length}</span>
                </div>
                {tasks.length === 0 && <p className="px-1 py-3 text-center text-xs text-muted">Nothing here</p>}
                <ul className="flex flex-col gap-2">
                  {tasks.map((task) => {
                    const back = neighbour(column, -1);
                    const next = neighbour(column, 1);
                    return (
                      <li
                        key={task.id}
                        draggable
                        onDragStart={(e) => e.dataTransfer.setData("text/plain", String(task.id))}
                        className="rounded-lg border border-border bg-surface p-2 text-sm"
                      >
                        <div className="break-words">{task.title}</div>
                        <div className="mt-2 flex items-center gap-1">
                          <Button
                            variant="ghost"
                            className="px-2 py-1 text-xs"
                            disabled={!back || busy}
                            onClick={() => back && void move(task, back)}
                            aria-label={back ? `Move ${task.title} to ${COLUMN_LABELS[back]}` : undefined}
                          >
                            ←
                          </Button>
                          <Button
                            variant="ghost"
                            className="px-2 py-1 text-xs"
                            disabled={!next || busy}
                            onClick={() => next && void move(task, next)}
                            aria-label={next ? `Move ${task.title} to ${COLUMN_LABELS[next]}` : undefined}
                          >
                            →
                          </Button>
                          <Button
                            variant="danger"
                            className="ml-auto px-2 py-1 text-xs"
                            disabled={busy}
                            onClick={() => void run(() => f9.remove(task.id), "Could not delete the task")}
                            aria-label={`Delete ${task.title}`}
                          >
                            ✕
                          </Button>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
        </div>
      )}
      <p className="mt-3 text-xs text-muted">Drag tasks between columns, or use the ← → buttons.</p>
    </Card>
  );
}

export function ProjectsPanel({
  projects,
  clients,
  onChanged,
}: {
  projects: ProjectItem[];
  clients: ClientItem[];
  onChanged: () => void;
}) {
  const [selected, setSelected] = useState<number | null>(null);
  const clientName = (id: number) => clients.find((c) => c.id === id)?.title ?? "Unknown client";
  const current = projects.find((p) => p.id === selected) ?? projects[0];

  return (
    <div className="grid gap-4 lg:grid-cols-[18rem_1fr]">
      <div className="flex flex-col gap-4">
        <Card title={`Projects (${projects.length})`}>
          {projects.length === 0 && <Empty>No projects yet.</Empty>}
          <ul className="flex flex-col gap-1">
            {projects.map((p) => (
              <li key={p.id}>
                <button
                  type="button"
                  onClick={() => setSelected(p.id)}
                  aria-current={current?.id === p.id}
                  className={cx(
                    "w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-background",
                    current?.id === p.id && "bg-accent-soft",
                  )}
                >
                  <div className="flex items-center gap-2">
                    <span className="min-w-0 flex-1 truncate font-medium">{p.title}</span>
                    <span className={cx(badge, statusTone(p.data.status))}>{label(p.data.status)}</span>
                  </div>
                  <div className="truncate text-xs text-muted">{clientName(p.data.client_id)}</div>
                </button>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="New project">
          <NewProject
            clients={clients}
            onCreated={(id) => {
              setSelected(id);
              onChanged();
            }}
          />
        </Card>
      </div>
      {current ? (
        <BoardView key={current.id} project={current} onChanged={onChanged} />
      ) : (
        <Card>
          <Empty>Create a project to get its kanban board.</Empty>
        </Card>
      )}
    </div>
  );
}

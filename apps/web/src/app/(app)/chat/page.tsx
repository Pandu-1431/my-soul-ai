"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, type KeyboardEvent, Suspense, useEffect, useRef, useState } from "react";

import { Markdown } from "@/components/markdown";
import { Button, cx, ErrorText, inputClass, Spinner } from "@/components/ui";
import { api, ApiError, type Schemas, unwrap } from "@/lib/api";
import { shortTime } from "@/lib/format";
import { useApi } from "@/lib/use-api";

import { appendTranscript, type VoiceLang } from "../d/voice/speech-text";
import { useReadAloud, useSpeechSupport, useSpeechToText, useVoicePrefs } from "../d/voice/use-speech";

type Message = Schemas["MessageOut"] & { pending?: boolean };
type ChatMeta = Pick<
  Schemas["ChatResponse"],
  "department" | "routing_method" | "status" | "relevant_memories" | "memories_shared_with_ai"
> & { knowledge_sources?: Schemas["ChatKnowledgeSource"][] };

function ChatScreen() {
  const router = useRouter();
  const params = useSearchParams();
  const conversationId = Number(params.get("c")) || null;
  const [departmentId, setDepartmentId] = useState(params.get("d") ?? "");

  const departments = useApi(() => unwrap(api.GET("/api/departments")));
  const conversations = useApi(() =>
    unwrap(api.GET("/api/conversations", { params: { query: { limit: 50 } } })),
  );
  const history = useApi(
    async () =>
      conversationId
        ? unwrap(
            api.GET("/api/conversations/{conversation_id}/messages", {
              params: { path: { conversation_id: conversationId }, query: { limit: 200 } },
            }),
          )
        : [],
    String(conversationId),
  );

  // Messages sent in this view, shown after the loaded history until it reloads.
  const [sent, setSent] = useState<Message[]>([]);
  const [meta, setMeta] = useState<ChatMeta | null>(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [research, setResearch] = useState(false);
  const scroller = useRef<HTMLDivElement>(null);

  // Voice (Web Speech API in the browser; buttons are hidden where unsupported).
  const speech = useSpeechSupport();
  const voice = useVoicePrefs();
  const mic = useSpeechToText(voice.pref.recognition_lang as VoiceLang, (text) =>
    setDraft((d) => appendTranscript(d, text)),
  );
  const reader = useReadAloud();
  const readAloud = (m: Message) =>
    reader.speak(String(m.id), m.content, { rate: voice.pref.rate, lang: voice.pref.recognition_lang });

  const messages: Message[] = [...(history.data ?? []), ...sent];
  // Scroll only the message list (scrollIntoView would also scroll the page itself).
  useEffect(() => {
    const el = scroller.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [messages.length]);

  function openConversation(id: number | null) {
    reader.stop();
    setSent([]);
    setMeta(null);
    setError("");
    router.replace(id ? `/chat?c=${id}` : "/chat");
  }

  async function send(event?: FormEvent) {
    event?.preventDefault();
    const text = draft.trim();
    if (!text || busy) return;
    if (mic.listening) mic.stop();
    setBusy(true);
    setError("");
    setDraft("");
    const optimistic: Message = {
      id: -Date.now(),
      conversation_id: conversationId ?? 0,
      role: "user",
      content: text,
      department_id: null,
      created_at: new Date().toISOString(),
      pending: true,
    };
    setSent((s) => [...s, optimistic]);
    try {
      const reply = await unwrap(
        api.POST("/api/chat", {
          body: {
            message: text,
            conversation_id: conversationId,
            department_id: departmentId || null,
            research,
          },
        }),
      );
      setMeta(reply);
      if (voice.pref.speak_replies && speech.canSpeak) readAloud(reply.assistant_message);
      setSent((s) => [...s.filter((m) => m !== optimistic), reply.user_message, reply.assistant_message]);
      if (reply.conversation_id !== conversationId) {
        router.replace(`/chat?c=${reply.conversation_id}`);
        setSent([]);
      }
      conversations.reload();
    } catch (err) {
      setSent((s) => s.filter((m) => m !== optimistic));
      setDraft(text);
      setError(err instanceof ApiError ? err.message : "Message not sent. Check your connection.");
    } finally {
      setBusy(false);
    }
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void send();
    }
  }

  const departmentName = (id: string | null) =>
    departments.data?.find((d) => d.id === id)?.name ?? id ?? "";

  return (
    <div className="flex h-[calc(100dvh-5rem)] md:h-dvh">
      <aside className="hidden w-72 shrink-0 flex-col border-r border-border bg-surface lg:flex">
        <div className="p-3">
          <Button className="w-full" onClick={() => openConversation(null)}>
            New conversation
          </Button>
        </div>
        <ul className="flex-1 overflow-y-auto px-2 pb-3">
          {conversations.data?.map((c) => (
            <li key={c.id}>
              <Link
                href={`/chat?c=${c.id}`}
                onClick={() => setSent([])}
                className={cx(
                  "block rounded-lg px-3 py-2 text-sm",
                  c.id === conversationId ? "bg-accent-soft text-accent" : "hover:bg-background",
                )}
              >
                <div className="truncate">{c.title}</div>
                <div className="text-xs text-muted">{shortTime(c.updated_at)}</div>
              </Link>
            </li>
          ))}
        </ul>
      </aside>

      <section className="flex min-w-0 flex-1 flex-col">
        <div className="flex items-center gap-2 border-b border-border bg-surface px-4 py-2">
          <select
            aria-label="Department"
            className={cx(inputClass, "w-auto max-w-[60%] py-1.5")}
            value={departmentId}
            onChange={(e) => setDepartmentId(e.target.value)}
          >
            <option value="">Auto (route by topic)</option>
            {departments.data?.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </select>
          {meta && (
            <span className="truncate text-xs text-muted">
              → {meta.department.name}
              {meta.routing_method === "ai_suggested" && " (chosen by AI)"}
              {meta.status === "mock" && " · mock AI"}
              {meta.status === "gateway_unavailable" && " · AI unavailable"}
              {meta.relevant_memories.length > 0 && (
                <span title={meta.relevant_memories.map((m) => m.title).join(", ")}>
                  {` · ${meta.relevant_memories.length} memor${meta.relevant_memories.length === 1 ? "y" : "ies"} matched`}
                  {meta.memories_shared_with_ai ? " (shared with AI)" : " (not shared)"}
                </span>
              )}
              {meta.knowledge_sources && meta.knowledge_sources.length > 0 && (
                <span title={meta.knowledge_sources.map((k) => `[${k.ref}] ${k.title}`).join("\n")}>
                  {` · ${meta.knowledge_sources.length} knowledge-base source${meta.knowledge_sources.length === 1 ? "" : "s"} (${meta.knowledge_sources.map((k) => k.ref).join(", ")})`}
                </span>
              )}
            </span>
          )}
          <button className="ml-auto text-xs text-accent lg:hidden" onClick={() => openConversation(null)}>
            New
          </button>
        </div>

        <div ref={scroller} className="flex-1 overflow-y-auto px-4 py-4">
          {history.loading && conversationId && <Spinner label="Loading conversation" />}
          {!conversationId && messages.length === 0 && (
            <div className="mx-auto mt-16 max-w-md text-center text-sm text-muted">
              <p className="text-base font-medium text-foreground">Ask anything.</p>
              <p className="mt-1">
                Questions are routed to the right department automatically: try a UPSC topic, a
                daily plan, or <code>CSAT CALC: 15% of 240</code>.
              </p>
            </div>
          )}
          <ol className="mx-auto flex max-w-3xl flex-col gap-3">
            {messages.map((m) => (
              <li key={m.id} className={cx("flex", m.role === "user" ? "justify-end" : "justify-start")}>
                <div
                  className={cx(
                    "max-w-[85%] rounded-2xl px-4 py-2",
                    m.role === "user"
                      ? "bg-accent text-white"
                      : "border border-border bg-surface",
                    m.pending && "opacity-70",
                  )}
                >
                  {m.role === "assistant" ? (
                    <>
                      <Markdown>{m.content}</Markdown>
                      <div className="mt-1 flex flex-wrap gap-x-3 text-[11px] text-muted">
                        {m.department_id && <span>{departmentName(m.department_id)}</span>}
                        {speech.canSpeak && (
                          <button
                            type="button"
                            className="text-accent hover:underline"
                            onClick={() => (reader.speakingId === String(m.id) ? reader.stop() : readAloud(m))}
                          >
                            {reader.speakingId === String(m.id) ? "■ Stop reading" : "🔊 Read aloud"}
                          </button>
                        )}
                        {m.research_report_id && (
                          <Link href={`/research?r=${m.research_report_id}`} className="text-accent hover:underline">
                            Sources &amp; claims →
                          </Link>
                        )}
                      </div>
                    </>
                  ) : (
                    <p className="text-sm whitespace-pre-wrap">{m.content}</p>
                  )}
                </div>
              </li>
            ))}
            {busy && (
              <li>
                <Spinner label={research ? "Finding sources and thinking" : "Thinking"} />
              </li>
            )}
          </ol>
        </div>

        <form onSubmit={send} className="border-t border-border bg-surface p-3">
          <div className="mx-auto flex max-w-3xl items-end gap-2">
            <textarea
              aria-label="Message"
              rows={1}
              maxLength={10000}
              placeholder={mic.listening ? mic.interim || "Listening…" : "Message MY SOUL AI…"}
              className={cx(inputClass, "max-h-40 min-h-10 resize-none")}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={onKeyDown}
            />
            {speech.canListen && (
              <button
                type="button"
                aria-pressed={mic.listening}
                aria-label={mic.listening ? "Stop voice input" : "Speak your message"}
                title={mic.listening ? "Stop listening" : "Speak your message"}
                onClick={mic.listening ? mic.stop : mic.start}
                className={cx(
                  "shrink-0 rounded-lg border px-2.5 py-2 text-sm",
                  mic.listening ? "animate-pulse border-accent bg-accent-soft text-accent" : "border-border text-muted",
                )}
              >
                {mic.listening ? "■" : "🎤"}
              </button>
            )}
            <button
              type="button"
              aria-pressed={research}
              title="Research this: find sources and answer with citations"
              onClick={() => setResearch((r) => !r)}
              className={cx(
                "shrink-0 rounded-lg border px-2.5 py-2 text-sm",
                research ? "border-accent bg-accent-soft text-accent" : "border-border text-muted",
              )}
            >
              🔎<span className="ml-1 hidden sm:inline">Research</span>
            </button>
            <Button type="submit" disabled={busy || !draft.trim()}>
              Send
            </Button>
          </div>
          <div className="mx-auto max-w-3xl">
            <ErrorText>{error || history.error || mic.error}</ErrorText>
          </div>
        </form>
      </section>
    </div>
  );
}

export default function ChatPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <ChatScreen />
    </Suspense>
  );
}

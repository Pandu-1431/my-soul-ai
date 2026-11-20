"use client";

import Link from "next/link";
import { useState } from "react";

import { PageHeader } from "@/components/app-shell";
import { Button, Card, cx, ErrorText, Field, inputClass, Spinner } from "@/components/ui";
import { ApiError } from "@/lib/api";

import { appendTranscript, clampRate, toSpeechText, VOICE_LANGS, type VoiceLang } from "./speech-text";
import { useReadAloud, useSpeechSupport, useSpeechToText, useVoicePrefs, type VoicePref } from "./use-speech";

const SAMPLE = `## Today's plan
- **Read** the newspaper for *30 minutes*
- Revise Article 21 [S1]
- Practice: $\\frac{3}{4}$ of 240 = 180`;

function Supported({ ok, yes, no }: { ok: boolean; yes: string; no: string }) {
  return (
    <li className="flex items-start gap-2">
      <span aria-hidden className={ok ? "text-success" : "text-warning"}>
        {ok ? "✓" : "!"}
      </span>
      <span>{ok ? yes : no}</span>
    </li>
  );
}

export default function VoicePage() {
  const support = useSpeechSupport();
  const prefs = useVoicePrefs();
  // Unsaved edits; null means "show what is saved".
  const [edit, setEdit] = useState<VoicePref | null>(null);
  const pref = edit ?? prefs.pref;
  const change = (patch: Partial<VoicePref>) => setEdit({ ...pref, ...patch });
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState("");
  const [saveError, setSaveError] = useState("");

  const [transcript, setTranscript] = useState("");
  const mic = useSpeechToText(pref.recognition_lang as VoiceLang, (text) =>
    setTranscript((t) => appendTranscript(t, text)),
  );

  const [sample, setSample] = useState(SAMPLE);
  const reader = useReadAloud();
  const reading = reader.speakingId === "sample";

  async function save() {
    setSaving(true);
    setSaveError("");
    setSaveMessage("");
    try {
      await prefs.save(pref);
      setEdit(null);
      setSaveMessage("Saved. Chat will use these settings.");
    } catch (err) {
      setSaveError(err instanceof ApiError ? err.message : "Could not save. Check your connection.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <PageHeader
        title="Voice & Cross-Platform Control"
        subtitle="Talk to MY SOUL AI and hear replies. Speech runs in your browser: free, no AI provider involved."
      />
      <div className="grid gap-4 px-4 pb-8 md:px-8 lg:grid-cols-2">
        <Card title="This browser">
          <ul className="flex flex-col gap-1.5 text-sm">
            <Supported
              ok={support.canListen}
              yes="Speech to text works here (mic button in Chat)."
              no="No speech to text in this browser (e.g. Firefox). Use Chrome, Edge or Safari, or your phone keyboard's mic key."
            />
            <Supported
              ok={support.canSpeak}
              yes="Read aloud works here."
              no="Read aloud is not available in this browser."
            />
            <Supported
              ok={support.secure}
              yes="Secure connection: the microphone is allowed."
              no="Not a secure (HTTPS) page: browsers block the microphone here."
            />
          </ul>
          <p className="mt-3 text-xs text-muted">
            Privacy: in Chrome and Edge, speech recognition sends your audio to the browser maker&apos;s speech
            service. Safari on iPhone and Mac can recognise speech on the device. Read aloud uses voices on your
            device.
          </p>
        </Card>

        <Card title="Preferences" action={prefs.loading && <Spinner label="Loading" />}>
          <div className="flex flex-col gap-3">
            <Field label="Speech language">
              <select
                className={inputClass}
                value={pref.recognition_lang}
                onChange={(e) => change({ recognition_lang: e.target.value as VoiceLang })}
              >
                {VOICE_LANGS.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.label}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={`Reading speed: ${pref.rate.toFixed(1)}×`}>
              <input
                type="range"
                min={0.5}
                max={2}
                step={0.1}
                value={pref.rate}
                onChange={(e) => change({ rate: clampRate(Number(e.target.value)) })}
                className="w-full accent-accent"
              />
            </Field>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={pref.speak_replies}
                onChange={(e) => change({ speak_replies: e.target.checked })}
              />
              Read new chat replies aloud automatically
            </label>
            <p className="text-xs text-muted">
              {prefs.saved ? "Using your saved settings." : "Default settings (nothing saved yet)."}
              {edit && " You have unsaved changes."}
            </p>
            <ErrorText>{saveError || (prefs.error && `Could not load saved settings: ${prefs.error}`)}</ErrorText>
            {saveMessage && <p className="text-sm text-success">{saveMessage}</p>}
            <div className="flex gap-2">
              <Button onClick={() => void save()} disabled={saving || prefs.loading} className="flex-1">
                {saving ? "Saving…" : "Save settings"}
              </Button>
              {edit && (
                <Button variant="ghost" onClick={() => setEdit(null)}>
                  Undo
                </Button>
              )}
            </div>
          </div>
        </Card>

        <Card title="Test the microphone">
          {support.canListen ? (
            <div className="flex flex-col gap-3">
              <p className="text-sm text-muted">
                Press Start and speak in{" "}
                {VOICE_LANGS.find((l) => l.code === pref.recognition_lang)?.label ?? pref.recognition_lang}. It stops
                after a short pause.
              </p>
              <div className="flex gap-2">
                <Button onClick={mic.listening ? mic.stop : mic.start} className="flex-1">
                  {mic.listening ? "■ Stop" : "🎤 Start"}
                </Button>
                <Button variant="ghost" onClick={() => setTranscript("")} disabled={!transcript}>
                  Clear
                </Button>
              </div>
              <div
                aria-live="polite"
                className={cx(
                  "min-h-20 rounded-lg border border-border bg-background p-3 text-sm break-words",
                  mic.listening && "border-accent",
                )}
              >
                {transcript}
                {mic.interim && <span className="text-muted"> {mic.interim}</span>}
                {!transcript && !mic.interim && (
                  <span className="text-muted">{mic.listening ? "Listening…" : "What you say appears here."}</span>
                )}
              </div>
              <ErrorText>{mic.error}</ErrorText>
            </div>
          ) : (
            <p className="text-sm text-muted">
              This browser cannot turn speech into text. On a phone, the microphone key on your keyboard still works
              in the chat box.
            </p>
          )}
        </Card>

        <Card title="Try read aloud">
          {support.canSpeak ? (
            <div className="flex flex-col gap-3">
              <Field label="Text (Markdown and maths are cleaned up before reading)">
                <textarea
                  rows={5}
                  className={inputClass}
                  value={sample}
                  maxLength={5000}
                  onChange={(e) => setSample(e.target.value)}
                />
              </Field>
              <div className="rounded-lg bg-background p-3 text-xs text-muted">
                <div className="mb-1 font-medium">What will be spoken</div>
                <p className="whitespace-pre-wrap break-words">{toSpeechText(sample) || "(nothing to read)"}</p>
              </div>
              <Button
                onClick={() =>
                  reading
                    ? reader.stop()
                    : reader.speak("sample", sample, { rate: pref.rate, lang: pref.recognition_lang })
                }
                disabled={!reading && !toSpeechText(sample)}
              >
                {reading ? "■ Stop" : `🔊 Read aloud at ${pref.rate.toFixed(1)}×`}
              </Button>
            </div>
          ) : (
            <p className="text-sm text-muted">Read aloud is not available in this browser.</p>
          )}
        </Card>

        <Card title="Use on phone and Mac" className="lg:col-span-2">
          <div className="grid gap-4 text-sm md:grid-cols-3">
            <div>
              <h3 className="font-medium">Android (Chrome)</h3>
              <p className="mt-1 text-muted">
                Open MY SOUL AI, tap the ⋮ menu, then <strong>Install app</strong> or{" "}
                <strong>Add to Home screen</strong>. It opens full-screen like an app; the mic button works in Chat.
              </p>
            </div>
            <div>
              <h3 className="font-medium">iPhone / iPad (Safari)</h3>
              <p className="mt-1 text-muted">
                Tap <strong>Share</strong> (the square with an arrow), then <strong>Add to Home Screen</strong>. Allow
                the microphone when Safari asks.
              </p>
            </div>
            <div>
              <h3 className="font-medium">Mac</h3>
              <p className="mt-1 text-muted">
                Chrome or Edge: click the <strong>Install</strong> icon in the address bar. Safari: File →{" "}
                <strong>Add to Dock</strong>.
              </p>
            </div>
          </div>
          <p className="mt-4 rounded-lg bg-accent-soft p-3 text-sm">
            Installing and using the microphone on another device needs the <strong>online HTTPS version</strong> of
            MY SOUL AI, which is coming later. Right now the app runs on this computer only (localhost), where the
            microphone already works in Chat.
          </p>
          <p className="mt-3 text-sm text-muted">
            Ready to try? Open{" "}
            <Link href="/chat" className="text-accent">
              Chat
            </Link>{" "}
            and press 🎤, or use 🔊 Read aloud under any reply.
          </p>
        </Card>
      </div>
    </>
  );
}

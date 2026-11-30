"use client";

/**
 * Browser speech for MY SOUL AI (Web Speech API: free, no keys, nothing installed).
 * - useSpeechSupport: feature detection (Firefox has no speech recognition).
 * - useSpeechToText: microphone -> text.
 * - useReadAloud: text -> speech, one message at a time, Markdown/LaTeX stripped.
 * - useVoicePrefs: the owner's saved language, rate and "speak replies" choice.
 */

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

import { api, type Schemas, unwrap } from "@/lib/api";
import { useApi } from "@/lib/use-api";

import { clampRate, recognitionErrorMessage, splitForSpeech, toSpeechText, type VoiceLang } from "./speech-text";

// SpeechRecognition is not in TypeScript's DOM types; this is the part we use.
type RecognitionResultEvent = { resultIndex: number; results: SpeechRecognitionResultList };
type RecognitionErrorEvent = { error: string };
type Recognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: RecognitionResultEvent) => void) | null;
  onerror: ((event: RecognitionErrorEvent) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
};
type RecognitionConstructor = new () => Recognition;

function recognitionConstructor(): RecognitionConstructor | undefined {
  if (typeof window === "undefined") return undefined;
  const w = window as unknown as {
    SpeechRecognition?: RecognitionConstructor;
    webkitSpeechRecognition?: RecognitionConstructor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition;
}

function synthesis(): SpeechSynthesis | undefined {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return undefined;
  return typeof SpeechSynthesisUtterance === "undefined" ? undefined : window.speechSynthesis;
}

// Support never changes while the page is open, so there is nothing to subscribe to.
const noSubscription = () => () => {};

/** What this browser can do. False during server rendering and the first paint. */
export function useSpeechSupport() {
  const canListen = useSyncExternalStore(noSubscription, () => recognitionConstructor() !== undefined, () => false);
  const canSpeak = useSyncExternalStore(noSubscription, () => synthesis() !== undefined, () => false);
  const secure = useSyncExternalStore(noSubscription, () => window.isSecureContext, () => true);
  return { canListen, canSpeak, secure };
}

/**
 * Speech to text. `onFinal` receives each finished phrase; `interim` shows words
 * still being recognised. Listening stops by itself after a pause.
 */
export function useSpeechToText(lang: VoiceLang, onFinal: (text: string) => void) {
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState("");
  const recognition = useRef<Recognition | null>(null);
  const latestOnFinal = useRef(onFinal);

  useEffect(() => {
    latestOnFinal.current = onFinal;
  });
  useEffect(() => () => recognition.current?.abort(), []);

  const stop = useCallback(() => recognition.current?.stop(), []);

  const start = useCallback(() => {
    const Constructor = recognitionConstructor();
    if (!Constructor) {
      setError("This browser cannot turn speech into text. Try Chrome, Edge or Safari.");
      return;
    }
    recognition.current?.abort();
    const rec = new Constructor();
    rec.lang = lang;
    rec.continuous = false;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    rec.onresult = (event) => {
      let pending = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        const text = result[0]?.transcript ?? "";
        if (result.isFinal) latestOnFinal.current(text);
        else pending += text;
      }
      setInterim(pending);
    };
    rec.onerror = (event) => setError(recognitionErrorMessage(event.error));
    rec.onend = () => {
      if (recognition.current === rec) recognition.current = null;
      setListening(false);
      setInterim("");
    };
    recognition.current = rec;
    setError("");
    setInterim("");
    try {
      rec.start();
      setListening(true);
    } catch {
      recognition.current = null;
      setError("Could not start the microphone. Try again.");
    }
  }, [lang]);

  return { listening, interim, error, start, stop };
}

function pickVoice(engine: SpeechSynthesis, lang: string): SpeechSynthesisVoice | undefined {
  const voices = engine.getVoices();
  return (
    voices.find((v) => v.lang.replace("_", "-") === lang) ??
    voices.find((v) => v.lang.toLowerCase().startsWith(lang.slice(0, 2).toLowerCase()))
  );
}

/**
 * Read text aloud. `speakingId` names what is being read (e.g. a message id) so
 * one button can show "Stop". Starting a new reading stops the previous one.
 */
export function useReadAloud() {
  const [speakingId, setSpeakingId] = useState<string | null>(null);
  // Each reading gets a number; events from a cancelled reading are ignored.
  const reading = useRef(0);

  useEffect(
    () => () => {
      reading.current++;
      synthesis()?.cancel();
    },
    [],
  );

  const stop = useCallback(() => {
    reading.current++;
    synthesis()?.cancel();
    setSpeakingId(null);
  }, []);

  /** Returns false when there was nothing to say or speech is unsupported. */
  const speak = useCallback(
    (id: string, markdown: string, options: { rate?: number; lang?: string } = {}): boolean => {
      const engine = synthesis();
      const chunks = splitForSpeech(toSpeechText(markdown));
      reading.current++;
      engine?.cancel();
      if (!engine || chunks.length === 0) {
        setSpeakingId(null);
        return false;
      }
      const mine = reading.current;
      const lang = options.lang ?? "en-IN";
      const voice = pickVoice(engine, lang);
      const done = () => {
        if (reading.current === mine) setSpeakingId(null);
      };
      chunks.forEach((chunk, index) => {
        const utterance = new SpeechSynthesisUtterance(chunk);
        utterance.lang = lang;
        utterance.rate = clampRate(options.rate ?? 1);
        if (voice) utterance.voice = voice;
        utterance.onerror = done;
        if (index === chunks.length - 1) utterance.onend = done;
        engine.speak(utterance);
      });
      setSpeakingId(id);
      return true;
    },
    [],
  );

  return { speakingId, speak, stop };
}

export type VoicePref = Required<Pick<Schemas["VoicePrefOut"], "recognition_lang" | "speak_replies" | "rate">>;
export const DEFAULT_VOICE_PREF: VoicePref = { recognition_lang: "en-IN", speak_replies: false, rate: 1 };

/** The saved voice preference (defaults while loading or if it cannot be loaded). */
export function useVoicePrefs() {
  const prefs = useApi(() => unwrap(api.GET("/api/d/voice/preferences")));
  const data = prefs.data;
  const saved = data?.saved ?? false;
  const pref: VoicePref = {
    recognition_lang: data?.recognition_lang ?? DEFAULT_VOICE_PREF.recognition_lang,
    speak_replies: data?.speak_replies ?? DEFAULT_VOICE_PREF.speak_replies,
    rate: data?.rate ?? DEFAULT_VOICE_PREF.rate,
  };
  async function save(next: VoicePref) {
    await unwrap(api.PUT("/api/d/voice/preferences", { body: next }));
    prefs.reload();
  }
  return { pref, saved, loading: prefs.loading, error: prefs.error, save };
}

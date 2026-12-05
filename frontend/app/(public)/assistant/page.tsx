"use client";

import React, { useState } from "react";
import Link from "next/link";
import { RotateCcw, Send, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api-client";
import { EmergencyCard } from "@/components/ui/EmergencyCard";

interface AssistantResponse {
  mode: "standard" | "emergency" | "crisis_support";
  provider_mode?: string;
  answer: string;
  citations: { type: string; title: string; slug: string }[];
  disclaimer: string;
}

interface ChatTurn {
  role: "user" | "assistant";
  text?: string;
  data?: AssistantResponse;
  error?: string;
  failedQuery?: string;
}

const STARTER_QUESTIONS = [
  "What is cyberstalking?",
  "How do I preserve evidence safely?",
  "How do I secure my Telegram and Facebook privacy?",
  "I am in immediate danger right now",
];

export default function AssistantPage() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatTurn[]>([]);

  async function submitQuestion(text: string, retryIndex?: number) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    const history = messages
      .filter((m) => !m.error && (m.text || m.data?.answer))
      .slice(-10)
      .map((m) => ({
        role: m.role,
        content: m.role === "user" ? (m.text || "") : (m.data?.answer || ""),
      }));

    if (retryIndex === undefined) {
      setQuery("");
      setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    } else {
      setMessages((prev) => prev.filter((_, idx) => idx !== retryIndex));
    }
    setLoading(true);
    try {
      const res = await apiFetch<AssistantResponse>("/assistant/chat", {
        method: "POST",
        body: JSON.stringify({ query: trimmed, locale: "en", history }),
      });
      setMessages((prev) => [...prev, { role: "assistant", data: res }]);
    } catch (err) {
      const errMsg = err instanceof Error ? err.message : "Could not reach the assistant service.";
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          error: `${errMsg} You can retry or browse /learn, /safety, and /support.`,
          failedQuery: trimmed,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleFormSubmit(e: React.FormEvent) {
    e.preventDefault();
    submitQuestion(query);
  }

  function handleClear() {
    setMessages([]);
    setQuery("");
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 space-y-6">
      <title>Help — SafeVoice</title>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold">AI Awareness Assistant</h1>
          <p className="mt-1 text-xs text-[var(--sv-ink-muted)]">
            I am an AI awareness assistant, not a lawyer or the police. Conversations are not stored. Do not share
            names, phone numbers, or addresses.
          </p>
        </div>
        {messages.length > 0 && (
          <button
            type="button"
            onClick={handleClear}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--sv-border)] bg-[var(--sv-surface)] px-3 py-1.5 text-xs font-semibold hover:border-[var(--sv-primary)]"
          >
            <Trash2 className="h-3.5 w-3.5" /> Clear conversation
          </button>
        )}
      </div>

      {/* Clickable suggested questions that immediately submit */}
      <div className="flex flex-wrap gap-2" role="group" aria-label="Suggested questions">
        {STARTER_QUESTIONS.map((starter) => (
          <button
            key={starter}
            type="button"
            disabled={loading}
            onClick={() => submitQuestion(starter)}
            className={`rounded-full border px-3 py-1.5 text-xs font-medium transition disabled:opacity-50 ${
              starter.includes("immediate danger")
                ? "border-[#B3261E] bg-[#FFF4F2] text-[#B3261E] font-semibold hover:bg-[#FEE2E2]"
                : "border-[var(--sv-border)] bg-[var(--sv-surface)] hover:border-[var(--sv-primary)]"
            }`}
          >
            {starter}
          </button>
        ))}
      </div>

      {/* Conversation window */}
      <div
        className="space-y-4 min-h-[260px] rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-5"
        aria-live="polite"
      >
        {messages.length === 0 && (
          <p className="text-sm text-[var(--sv-ink-muted)]">
            Click a suggested question above or type your own question below.
          </p>
        )}
        {messages.map((m, i) => (
          <div
            key={i}
            className={`rounded-xl p-4 text-sm ${
              m.role === "user"
                ? "bg-[var(--sv-surface-alt)] ml-6 md:ml-12"
                : "border border-[var(--sv-border)] mr-2 md:mr-8"
            }`}
          >
            {m.role === "user" && <p className="font-medium">{m.text}</p>}
            {m.role === "assistant" && m.data && (
              <div className="space-y-3">
                {m.data.mode === "emergency" && <EmergencyCard />}
                <p className="whitespace-pre-line leading-relaxed">{m.data.answer}</p>
                {m.data.citations.length > 0 && (
                  <div className="flex flex-wrap gap-2 pt-1">
                    {m.data.citations.map((c) => (
                      <Link
                        key={c.slug}
                        href={c.slug}
                        className="rounded-lg bg-[var(--sv-primary)] px-2.5 py-1 text-xs font-semibold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
                      >
                        {c.title} →
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            )}
            {m.role === "assistant" && m.error && (
              <div className="space-y-2 text-[#B3261E]">
                <p className="text-xs font-semibold">{m.error}</p>
                {m.failedQuery && (
                  <button
                    type="button"
                    onClick={() => submitQuestion(m.failedQuery!, i)}
                    className="inline-flex items-center gap-1 rounded-lg border border-[#B3261E] px-2.5 py-1 text-xs font-semibold hover:bg-[#FFF4F2]"
                  >
                    <RotateCcw className="h-3 w-3" /> Retry
                  </button>
                )}
              </div>
            )}
          </div>
        ))}
        {loading && <p className="text-xs text-[var(--sv-ink-muted)]">Thinking...</p>}
      </div>

      {/* Composer */}
      <form onSubmit={handleFormSubmit} className="flex gap-2">
        <input
          type="text"
          aria-label="Ask the AI Awareness Assistant"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          maxLength={2000}
          placeholder="Ask a question (e.g., What is sextortion? How do I stay safe on Telegram?)..."
          className="flex-1 rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface)] px-4 py-2.5 text-sm"
        />
        <button
          type="submit"
          disabled={loading || !query.trim()}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--sv-primary)] px-4 py-2.5 text-sm font-semibold text-[var(--sv-on-primary)] sv-glow hover:bg-[var(--sv-primary-hover)] disabled:opacity-50 transition"
        >
          <Send className="h-4 w-4" /> Send
        </button>
      </form>
    </div>
  );
}

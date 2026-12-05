"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  HeartHandshake,
  Info,
  MessageCircle,
  RotateCcw,
  ShieldCheck,
} from "lucide-react";
import {
  FICTIONAL_NOTICE,
  FictionalScenario,
  ScenarioChoice,
} from "@/lib/scenarios-library";

export function ScenarioInteractivePlayer({ scenario }: { scenario: FictionalScenario }) {
  const [currentNodeId, setCurrentNodeId] = useState<string>(scenario.startNodeId);
  const [history, setHistory] = useState<
    { nodeId: string; choice: ScenarioChoice }[]
  >([]);

  const node = scenario.nodes[currentNodeId] ?? scenario.nodes[scenario.startNodeId];
  const lastChoice = history.length > 0 ? history[history.length - 1].choice : null;

  function handleSelectChoice(choice: ScenarioChoice) {
    setHistory((prev) => [...prev, { nodeId: currentNodeId, choice }]);
    setCurrentNodeId(choice.nextNodeId);
  }

  function handleReset() {
    setCurrentNodeId(scenario.startNodeId);
    setHistory([]);
  }

  return (
    <div className="space-y-8">
      {/* Visible Fictional Notice */}
      <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-surface-alt)] p-4 text-xs leading-relaxed">
        <strong>Fictional Scenario Notice:</strong> {FICTIONAL_NOTICE}
      </div>

      {/* Synthetic Digital Interface */}
      <section className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--sv-border)] bg-[#090E21] px-5 py-3 text-[#EEF6FF]">
          <div className="flex items-center gap-2 text-xs font-bold">
            <MessageCircle className="h-4 w-4 text-[#6A93F8]" />
            <span>{scenario.syntheticContext.platformLabel}</span>
            <span className="text-[#B8D4FF] opacity-85">• {scenario.syntheticContext.channelOrHandle}</span>
          </div>
          <span className="rounded-full bg-[#2949A6]/50 border border-[#6A93F8]/40 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wide text-[#B8D4FF]">
            Fictional Simulation
          </span>
        </div>

        {/* Fictional Participant Strip */}
        <div className="flex flex-wrap gap-3 border-b border-[var(--sv-border)] bg-[var(--sv-surface-alt)] px-5 py-3">
          {scenario.syntheticContext.participants.map((p) => (
            <div key={p.handle} className="flex items-center gap-2 text-xs">
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-[#2949A6] text-[10px] font-bold text-[#EEF6FF]">
                {p.avatarInitials}
              </div>
              <div>
                <div className="font-semibold leading-tight">{p.displayName}</div>
                <div className="text-[10px] text-[var(--sv-ink-muted)]">
                  {p.handle} • {p.roleNote}
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Scene Body */}
        <div className="p-5 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold">{node.title}</h2>
              <p className="text-xs text-[var(--sv-ink-muted)]">{node.sceneNote}</p>
            </div>
            {history.length > 0 && (
              <button
                type="button"
                onClick={handleReset}
                className="inline-flex items-center gap-1 rounded-lg border border-[var(--sv-border)] px-3 py-1.5 text-xs font-semibold hover:border-[var(--sv-primary)]"
              >
                <RotateCcw className="h-3.5 w-3.5" /> Start Over
              </button>
            )}
          </div>

          {/* Reflection on the user's most recent decision */}
          {lastChoice && (
            <div className="rounded-xl border border-[var(--sv-primary)]/30 bg-[var(--sv-surface-alt)] p-4 space-y-2 text-xs">
              <div className="font-bold text-[var(--sv-primary)]">
                You explored: {lastChoice.label}
              </div>
              <p className="leading-relaxed">{lastChoice.reflection}</p>
              <div className="grid gap-3 pt-1 sm:grid-cols-2">
                <div>
                  <div className="font-semibold text-emerald-700 dark:text-emerald-300 mb-1">
                    Advantages of this option
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-[var(--sv-ink-muted)]">
                    {lastChoice.advantages.map((a) => (
                      <li key={a}>{a}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <div className="font-semibold text-[var(--sv-primary)] mb-1">
                    Things to keep in mind
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-[var(--sv-ink-muted)]">
                    {lastChoice.limitations.map((l) => (
                      <li key={l}>{l}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}

          {/* Synthetic Messages / Posts */}
          {node.messages.length > 0 && (
            <div className="space-y-3 rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] p-4">
              {node.messages.map((m, i) => (
                <div
                  key={i}
                  className={`rounded-xl p-3 text-xs space-y-1 max-w-2xl ${
                    m.isSelf
                      ? "ml-auto bg-[#2949A6] text-[#EEF6FF] border border-[#6A93F8]/45"
                      : "bg-[var(--sv-surface)] border border-[var(--sv-border)]"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] opacity-85">
                    <span className="font-bold">
                      {m.senderName} <span className="font-mono font-normal">({m.senderHandle})</span>
                    </span>
                    <div className="flex items-center gap-2">
                      {m.badge && (
                        <span className="rounded bg-[#6A93F8]/25 px-1.5 py-0.5 text-[10px] font-semibold text-[#B8D4FF]">
                          {m.badge}
                        </span>
                      )}
                      <span>{m.timestamp}</span>
                    </div>
                  </div>
                  <p className="text-sm leading-relaxed">{m.body}</p>
                </div>
              ))}
            </div>
          )}

          {/* Decision Choices or Outcome */}
          {node.isOutcome ? (
            <div className="rounded-xl border border-emerald-600/30 bg-emerald-500/10 p-4 space-y-2">
              <div className="flex items-center gap-2 text-sm font-bold text-emerald-800 dark:text-emerald-300">
                <CheckCircle2 className="h-4 w-4" />
                <span>{node.title}</span>
              </div>
              <p className="text-sm leading-relaxed">{node.outcomeSummary}</p>
              <button
                type="button"
                onClick={handleReset}
                className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-[var(--sv-primary)] px-3.5 py-1.5 text-xs font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
              >
                <RotateCcw className="h-3.5 w-3.5" /> Try a different response
              </button>
            </div>
          ) : (
            node.choices &&
            node.choices.length > 0 && (
              <div className="space-y-2.5">
                <div className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">
                  {node.prompt || "What would you try?"}
                </div>
                <div className="grid gap-2.5">
                  {node.choices.map((c) => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => handleSelectChoice(c)}
                      className="w-full text-left rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] px-4 py-3 text-sm font-medium hover:border-[var(--sv-primary)] hover:bg-[var(--sv-surface-alt)] transition"
                    >
                      {c.label}
                    </button>
                  ))}
                </div>
              </div>
            )
          )}
        </div>
      </section>

      {/* Let's Talk About It — Compassionate Human Support Section */}
      <section
        id="lets-talk-about-it"
        className="rounded-2xl border border-[var(--sv-border)] bg-[var(--sv-surface)] p-6 md:p-8 space-y-6"
      >
        <div className="flex items-center gap-2.5 text-[var(--sv-primary)]">
          <HeartHandshake className="h-6 w-6" />
          <h2 className="text-2xl font-bold">Let&apos;s Talk About It</h2>
        </div>

        <div className="space-y-5">
          {/* A. Understanding the situation */}
          <div className="space-y-1.5">
            <h3 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)] flex items-center gap-1.5">
              <Info className="h-3.5 w-3.5" /> A. Understanding the situation
            </h3>
            <p className="text-sm leading-relaxed text-[var(--sv-ink)]">
              {scenario.letsTalkAboutIt.understanding}
            </p>
          </div>

          {/* B. A compassionate response */}
          <div className="rounded-xl bg-[var(--sv-surface-alt)] border border-[var(--sv-border)] p-4 space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">
              B. A compassionate response
            </h3>
            {scenario.letsTalkAboutIt.compassionateResponse.map((line) => (
              <p key={line} className="text-sm leading-relaxed">
                {line}
              </p>
            ))}
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            {/* C. Practical next steps */}
            <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] p-4 space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)] flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5" /> C. Practical next steps
              </h3>
              <ul className="list-disc pl-5 space-y-1.5 text-sm leading-relaxed">
                {scenario.letsTalkAboutIt.practicalNextSteps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ul>
            </div>

            {/* D. When someone should seek additional help */}
            <div className="rounded-xl border border-[var(--sv-border)] bg-[var(--sv-bg)] p-4 space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wide text-[var(--sv-primary)]">
                D. When someone should seek additional help
              </h3>
              <ul className="list-disc pl-5 space-y-1.5 text-sm leading-relaxed">
                {scenario.letsTalkAboutIt.whenToSeekHelp.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="flex flex-wrap gap-3 pt-2 text-xs">
            <Link
              href="/support"
              className="rounded-xl bg-[var(--sv-primary)] px-4 py-2 font-bold text-[var(--sv-on-primary)] sv-glow-sm hover:bg-[var(--sv-primary-hover)] transition"
            >
              Visit Support Directory
            </Link>
            <Link
              href="/safety"
              className="rounded-xl border border-[var(--sv-border)] px-4 py-2 font-semibold hover:border-[var(--sv-primary)]"
            >
              Digital Safety Guides
            </Link>
            <Link
              href="/assistant"
              className="rounded-xl border border-[var(--sv-border)] px-4 py-2 font-semibold hover:border-[var(--sv-primary)]"
            >
              Talk to Awareness Assistant
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}

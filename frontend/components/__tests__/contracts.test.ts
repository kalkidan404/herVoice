import { describe, expect, it, vi } from "vitest";
import { AI_DISCLAIMER } from "@/lib/api-client";
import { registerQuickExitCleanup, triggerQuickExit } from "@/components/ui/QuickExitButton";
import { SUPPORTED_LOCALES } from "@/lib/i18n/types";
import { en } from "@/lib/i18n/locales/en";
import { am } from "@/lib/i18n/locales/am";
import { om } from "@/lib/i18n/locales/om";
import { ti } from "@/lib/i18n/locales/ti";
import { so } from "@/lib/i18n/locales/so";
import { aa } from "@/lib/i18n/locales/aa";
import { DOCUMENTED_CASES, EVIDENCE_PRESERVATION_GUIDE, TFBGV_TYPES, WARNING_SIGNS_CHECKLIST } from "@/lib/educational-library";
import {
  EVERYDAY_SCENARIOS_TITLE,
  FICTIONAL_NOTICE,
  FICTIONAL_SCENARIOS,
} from "@/lib/scenarios-library";
import { PLATFORM_FILTERS, SAFETY_GUIDES } from "@/lib/safety-guides-library";

describe("SafeVoice frontend contracts & educational libraries", () => {
  it("exports the mandatory AI disclaimer verbatim", () => {
    expect(AI_DISCLAIMER).toBe("AI detection — requires human review. Not a finding of wrongdoing.");
  });

  it("provides complete TFGBV educational library and at least 5 documented cases", () => {
    expect(TFBGV_TYPES.length).toBe(11);
    expect(WARNING_SIGNS_CHECKLIST.length).toBeGreaterThanOrEqual(6);
    expect(EVIDENCE_PRESERVATION_GUIDE.whatToPreserve.length).toBeGreaterThanOrEqual(5);
    expect(DOCUMENTED_CASES.length).toBeGreaterThanOrEqual(5);
    for (const c of DOCUMENTED_CASES) {
      expect(c.sourceUrl.startsWith("https://")).toBe(true);
    }
  });

  it("provides safety guides for every platform filter", () => {
    const platformKeys = PLATFORM_FILTERS.filter((f) => f.key !== "all").map((f) => f.key);
    for (const pk of platformKeys) {
      const matching = SAFETY_GUIDES.filter((g) => g.platform === pk);
      expect(matching.length).toBeGreaterThanOrEqual(5);
    }
    for (const g of SAFETY_GUIDES) {
      expect(g.steps.length).toBeGreaterThanOrEqual(2);
      expect(g.officialLinks.length).toBeGreaterThanOrEqual(1);
    }
  });

  it("provides the 10 fictional Everyday Scenarios with branching choices and compassionate Let's Talk About It guidance", () => {
    expect(EVERYDAY_SCENARIOS_TITLE).toBe("Everyday Scenarios");
    expect(FICTIONAL_NOTICE).toContain("entirely fictional");
    expect(FICTIONAL_SCENARIOS.length).toBe(10);

    const expectedTitles = [
      "The Fake Account",
      "The Group Chat",
      "The Job Opportunity",
      "The Ex Who Never Leaves",
      "The Screenshot",
      "The Comment Section",
      "The Photo That Wasn't Shared",
      "The Anonymous Confession Page",
      "The Gaming Community",
      "The Scholarship Message",
    ];
    expect(FICTIONAL_SCENARIOS.map((s) => s.title)).toEqual(expectedTitles);

    for (const scenario of FICTIONAL_SCENARIOS) {
      expect(scenario.slug.length).toBeGreaterThan(3);
      expect(scenario.themes.length).toBeGreaterThanOrEqual(3);
      expect(scenario.syntheticContext.participants.length).toBeGreaterThanOrEqual(2);
      const startNode = scenario.nodes[scenario.startNodeId];
      expect(startNode).toBeDefined();
      expect(startNode.choices?.length).toBeGreaterThanOrEqual(2);
      for (const ch of startNode.choices || []) {
        expect(scenario.nodes[ch.nextNodeId]).toBeDefined();
        expect(ch.advantages.length).toBeGreaterThanOrEqual(1);
        expect(ch.limitations.length).toBeGreaterThanOrEqual(1);
      }
      expect(scenario.letsTalkAboutIt.understanding.length).toBeGreaterThan(30);
      expect(scenario.letsTalkAboutIt.compassionateResponse.length).toBeGreaterThanOrEqual(2);
      expect(scenario.letsTalkAboutIt.practicalNextSteps.length).toBeGreaterThanOrEqual(3);
      expect(scenario.letsTalkAboutIt.whenToSeekHelp.length).toBeGreaterThanOrEqual(3);
    }
  });

  it("executes registered Quick-Exit cleanup handlers immediately without network dependencies", () => {
    const stopSpy = vi.fn();
    const unregister = registerQuickExitCleanup(stopSpy);
    triggerQuickExit();
    expect(stopSpy).toHaveBeenCalledTimes(1);
    unregister();
  });

  it("provides complete translations for English and all 5 prioritized Ethiopian languages", () => {
    const dicts = { en, am, om, ti, so, aa };
    expect(SUPPORTED_LOCALES.map((l) => l.code)).toEqual(["en", "am", "om", "ti", "so", "aa"]);
    for (const code of Object.keys(dicts) as Array<keyof typeof dicts>) {
      const d = dicts[code];
      expect(d.nav.quickExit.length).toBeGreaterThan(1);
      expect(d.home.headline.length).toBeGreaterThan(5);
      expect(d.auth.createAccountButton.length).toBeGreaterThan(2);
      expect(d.capture.takeScreenshot.length).toBeGreaterThan(2);
      expect(d.assistant.title.length).toBeGreaterThan(2);
    }
    expect(/[\u1200-\u137F]/.test(am.home.headline)).toBe(true);
    expect(/[\u1200-\u137F]/.test(ti.home.headline)).toBe(true);
  });
});

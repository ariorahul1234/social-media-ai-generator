import { describe, expect, it } from "vitest";
import { relativeTime } from "@/lib/format";
import { targetsFor } from "@/lib/targets";
import { TEMPLATES, applyTemplate, findTemplate } from "@/lib/templates";
import type { GenerationOptions } from "@/lib/types";

const base: GenerationOptions = {
  topic: "My topic",
  audience: "",
  language: "auto",
  tone: "friendly",
  context: "",
  platforms: ["facebook"],
  youtube_formats: ["shorts"],
};

describe("templates", () => {
  it("pre-fills platforms, formats, tone and context but keeps the topic", () => {
    const t = findTemplate("gaming")!;
    const out = applyTemplate(base, t);
    expect(out.platforms).toEqual(["youtube", "tiktok"]);
    expect(out.youtube_formats).toEqual(["long_form", "shorts"]);
    expect(out.tone).toBe("energetic");
    expect(out.topic).toBe("My topic");
    expect(out.context).toBe(t.context);
  });

  it("does not overwrite context the user already typed", () => {
    const out = applyTemplate({ ...base, context: "Mine" }, findTemplate("shorts")!);
    expect(out.context).toBe("Mine");
  });

  it("only references valid platforms and has unique keys", () => {
    expect(new Set(TEMPLATES.map((t) => t.key)).size).toBe(TEMPLATES.length);
    for (const t of TEMPLATES) expect(targetsFor(t.platforms, t.youtube_formats).length).toBeGreaterThan(0);
    expect(findTemplate("nope")).toBeUndefined();
  });
});

describe("targetsFor", () => {
  it("mirrors the backend expansion", () => {
    expect(targetsFor(["youtube", "tiktok"], ["shorts", "long_form"])).toEqual([
      "youtube:shorts",
      "youtube:long_form",
      "tiktok:video",
    ]);
    expect(targetsFor(["youtube"], [])).toEqual(["youtube:shorts"]);
  });
});

describe("relativeTime", () => {
  const now = Date.parse("2026-12-09T12:00:00Z");
  it("formats recent times", () => {
    expect(relativeTime("2026-12-09T11:59:50Z", now)).toBe("just now");
    expect(relativeTime("2026-12-09T11:55:00Z", now)).toBe("5m ago");
    expect(relativeTime("2026-12-09T10:00:00Z", now)).toBe("2h ago");
    expect(relativeTime("2026-12-07T12:00:00Z", now)).toBe("2d ago");
  });
});

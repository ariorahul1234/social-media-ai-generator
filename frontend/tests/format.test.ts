import { describe, expect, it } from "vitest";
import { contentToText, fieldToText, formatDuration, isActive, textToField } from "@/lib/format";
import type { FieldSpec } from "@/lib/types";

const spec = (name: string, kind: FieldSpec["kind"], label = name): FieldSpec => ({
  name,
  label,
  kind,
  required: false,
  max_length: null,
  max_items: null,
  help: "",
});

describe("field formatting", () => {
  it("formats lists and hashtags for the clipboard", () => {
    expect(fieldToText(["#a", "#b"], "hashtags")).toBe("#a #b");
    expect(fieldToText(["one", "two"], "list")).toBe("one, two");
    expect(fieldToText(null, "text")).toBe("");
  });

  it("parses editor text back into field values", () => {
    expect(textToField("a, b\nc", "list")).toEqual(["a", "b", "c"]);
    expect(textToField("#a #b  c", "hashtags")).toEqual(["#a", "#b", "c"]);
    expect(textToField("Home Workout, Fitness", "hashtags")).toEqual(["Home Workout", "Fitness"]);
    expect(textToField(" keep spaces ", "text")).toBe(" keep spaces ");
  });

  it("builds copy-all text without notes or empty fields", () => {
    const text = contentToText(
      "TikTok",
      { hook: "Wait for it", caption: "", hashtags: ["#x"], notes: ["internal"] },
      [spec("hook", "text", "Hook"), spec("caption", "textarea", "Caption"), spec("hashtags", "hashtags", "Hashtags"), spec("notes", "list", "Notes")],
    );
    expect(text).toBe("TIKTOK\n\nHook:\nWait for it\n\nHashtags:\n#x");
    expect(text).not.toContain("internal");
  });
});

describe("helpers", () => {
  it("formats durations", () => {
    expect(formatDuration(42)).toBe("42s");
    expect(formatDuration(125)).toBe("2:05");
    expect(formatDuration(null)).toBe("—");
  });

  it("knows which states are still running", () => {
    expect(isActive("queued")).toBe(true);
    expect(isActive("generating")).toBe(true);
    expect(isActive("completed")).toBe(false);
    expect(isActive("failed")).toBe(false);
  });
});

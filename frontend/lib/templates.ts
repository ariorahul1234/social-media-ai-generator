import type { GenerationOptions, Platform, YouTubeFormat } from "./types";

/**
 * Templates are saved presets for the upload form (platforms, YouTube formats, tone and a
 * context hint). They only pre-fill options — the video itself is still analysed.
 */
export interface ContentTemplate {
  key: string;
  name: string;
  summary: string;
  icon: "gaming" | "shorts" | "tutorial" | "product" | "vlog" | "food";
  platforms: Platform[];
  youtube_formats: YouTubeFormat[];
  tone: string;
  context: string;
  popular?: boolean;
}

export const TEMPLATES: ContentTemplate[] = [
  {
    key: "gaming",
    name: "Gaming Video Pack",
    summary: "Tags + description + title for gameplay, reviews and highlights",
    icon: "gaming",
    platforms: ["youtube", "tiktok"],
    youtube_formats: ["long_form", "shorts"],
    tone: "energetic",
    context: "Gaming content. Mention the game title if it is visible or spoken.",
    popular: true,
  },
  {
    key: "shorts",
    name: "Shorts Pack",
    summary: "Short title + tags for every vertical-video platform",
    icon: "shorts",
    platforms: ["youtube", "instagram", "tiktok", "facebook"],
    youtube_formats: ["shorts"],
    tone: "energetic",
    context: "Short vertical clip. Keep hooks very short.",
    popular: true,
  },
  {
    key: "tutorial",
    name: "Tutorial / How-to",
    summary: "Searchable titles and step-focused descriptions",
    icon: "tutorial",
    platforms: ["youtube", "instagram"],
    youtube_formats: ["long_form"],
    tone: "educational",
    context: "Step-by-step tutorial.",
  },
  {
    key: "product",
    name: "Product Showcase",
    summary: "Benefit-led captions and clear calls to action",
    icon: "product",
    platforms: ["instagram", "tiktok", "facebook"],
    youtube_formats: ["shorts"],
    tone: "professional",
    context: "Product demo. Only mention features that are shown or said.",
  },
  {
    key: "vlog",
    name: "Vlog / Story",
    summary: "Personal, conversational copy for daily vlogs",
    icon: "vlog",
    platforms: ["youtube", "instagram", "facebook"],
    youtube_formats: ["long_form"],
    tone: "casual",
    context: "Personal vlog.",
  },
  {
    key: "food",
    name: "Recipe & Cooking",
    summary: "Ingredient-aware hooks and save-worthy captions",
    icon: "food",
    platforms: ["youtube", "instagram", "tiktok"],
    youtube_formats: ["shorts"],
    tone: "friendly",
    context: "Cooking video.",
  },
];

export function findTemplate(key: string | null | undefined): ContentTemplate | undefined {
  return TEMPLATES.find((t) => t.key === key);
}

/** Apply a template on top of the current form values, keeping what the user already typed. */
export function applyTemplate(opts: GenerationOptions, t: ContentTemplate): GenerationOptions {
  return {
    ...opts,
    platforms: [...t.platforms],
    youtube_formats: [...t.youtube_formats],
    tone: t.tone,
    context: opts.context?.trim() ? opts.context : t.context,
  };
}

import type { Platform, YouTubeFormat } from "./types";

const DEFAULT_FORMAT: Record<Exclude<Platform, "youtube">, string> = {
  instagram: "instagram:reels",
  tiktok: "tiktok:video",
  facebook: "facebook:reels",
};

/** Same expansion as the backend's targets_for(): platform choices → draft target keys. */
export function targetsFor(platforms: Platform[], youtubeFormats: YouTubeFormat[]): string[] {
  const out: string[] = [];
  for (const p of platforms) {
    if (p === "youtube") (youtubeFormats.length ? youtubeFormats : ["shorts"]).forEach((f) => out.push(`youtube:${f}`));
    else out.push(DEFAULT_FORMAT[p]);
  }
  return Array.from(new Set(out));
}

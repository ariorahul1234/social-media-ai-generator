import { BagIcon, BookIcon, CameraIcon, ChefIcon, ClapperIcon, GamepadIcon } from "./Icons";
import type { ContentTemplate } from "@/lib/templates";

const MAP = {
  gaming: { Icon: GamepadIcon, bg: "from-fuchsia-600 to-brand-700" },
  shorts: { Icon: ClapperIcon, bg: "from-brand-500 to-indigo-700" },
  tutorial: { Icon: BookIcon, bg: "from-sky-500 to-indigo-700" },
  product: { Icon: BagIcon, bg: "from-amber-500 to-rose-600" },
  vlog: { Icon: CameraIcon, bg: "from-emerald-500 to-teal-700" },
  food: { Icon: ChefIcon, bg: "from-orange-500 to-red-600" },
} as const;

export default function TemplateTile({ icon, size = "h-14 w-14" }: { icon: ContentTemplate["icon"]; size?: string }) {
  const { Icon, bg } = MAP[icon];
  return (
    <span className={`grid ${size} place-items-center rounded-2xl bg-gradient-to-br ${bg} text-white shadow-glow`}>
      <Icon className="h-7 w-7" />
    </span>
  );
}

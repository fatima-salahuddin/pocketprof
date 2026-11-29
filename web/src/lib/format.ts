export function relativeTime(iso: string | null): string {
  if (!iso) return "never";
  const t = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z").getTime();
  const s = Math.round((Date.now() - t) / 1000);
  if (s < 45) return "just now";
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short" });
}

export function shortDate(iso: string | null): string {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
}

/** A Classroom class often repeats its code at the start of its title; show the name without it. */
export function courseName(c: { code: string; title: string }): string {
  const title = c.title.trim();
  if (title.toLowerCase().startsWith(c.code.toLowerCase())) {
    const rest = title.slice(c.code.length).replace(/^[\s\u00b7:\u2013\u2014-]+/, "");
    if (rest) return rest;
  }
  return title;
}

/** Passages keep the line breaks of their source file; join the single ones so a sentence reads as one line.
 * A break before a list item or a heading is kept. */
export function flowText(s: string): string {
  return s.replace(/([^\n])\n(?!\n|\s*(?:[\u2022\u25e6*#-]|\d+[.)])\s)/g, "$1 ");
}

export function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

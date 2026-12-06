import type { ReactNode } from "react";

/** One authored icon set: 20px grid, 2px strokes, square caps and mitred joins, like ruled marker lines. */
const PATHS: Record<string, ReactNode> = {
  close: <path d="M5 5l10 10M15 5L5 15" />,
  menu: <path d="M3 5h14M3 10h14M3 15h14" />,
  arrow: <path d="M4 10h12M11 5l5 5-5 5" />,
  plus: <path d="M10 4v12M4 10h12" />,
  download: <path d="M10 3v10M5.5 9l4.5 4.5L14.5 9M4 17h12" />,
  upload: <path d="M10 14V4M5.5 8L10 3.5 14.5 8M4 17h12" />,
  external: <path d="M8 4H4v12h12v-4M11 4h5v5M16 4l-7 7" />,
  check: <path d="M4 10.5l4 4 8-9" />,
  signout: <path d="M8 4H4v12h4M12 6l4 4-4 4M16 10H8" />,
  sync: <path d="M16 10a6 6 0 0 1-10.6 3.8M4 10a6 6 0 0 1 10.6-3.8M15 3v3.5h-3.5M5 17v-3.5h3.5" />,
  sun: (
    <>
      <circle cx="10" cy="10" r="3.5" />
      <path d="M10 1.5v2M10 16.5v2M1.5 10h2M16.5 10h2M4 4l1.4 1.4M14.6 14.6L16 16M4 16l1.4-1.4M14.6 5.4L16 4" />
    </>
  ),
  moon: <path d="M16.5 12.5A7 7 0 0 1 7.5 3.5a7 7 0 1 0 9 9Z" />,
};

export type IconName = "close" | "menu" | "arrow" | "plus" | "download" | "upload" | "external" | "check"
  | "signout" | "sync" | "sun" | "moon";

export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 20 20" fill="none" stroke="currentColor"
         strokeWidth="2" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true" focusable="false">
      {PATHS[name]}
    </svg>
  );
}

/** The PocketProf mark (logo B, "The Pocket"): a pocket with a green source card tucked in it. The name and the
 *  promise in one shape: every answer comes from a card in your class's pocket. Below 32px the stitches and the
 *  card's lines are dropped so it still reads. */
export function Mark({ size = 28 }: { size?: number }) {
  const detail = size >= 24;
  return (
    <svg className="mark" width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <g className="mark-card">
        <rect className="mark-box" x="10.5" y="3.5" width="12" height="13" rx="1.2" transform="rotate(-9 16.5 10)" />
        {detail && (
          <g className="mark-card-lines" transform="rotate(-9 16.5 10)">
            <rect x="12.8" y="6.2" width="7" height="1.7" />
            <rect x="12.8" y="9.2" width="5" height="1.7" />
          </g>
        )}
      </g>
      <path className="mark-p" d="M5 12.5h22v9.6L16 28.5 5 22.1Z" />
      {detail && <path className="mark-stitch" d="M7.5 15.6h17" />}
    </svg>
  );
}

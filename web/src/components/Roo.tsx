import type { ReactNode } from "react";

/** Roo, the PocketProf kangaroo. Roo carries the class's source cards in its pouch: it pulls one out when the
 *  material answers the question, and shows an honestly empty pouch when it does not.
 *
 *  Where Roo may appear (brand guide, "Roo in the product"): sign-in, empty states, loading a class or notes,
 *  beside "Not in the class material", and real practice milestones. Never inside an answer or next to a
 *  citation, on safety, privacy or account errors, or on assessment screens. */
export type RooPose = "hello" | "looking" | "found" | "empty" | "done";

const LABEL: Record<RooPose, string> = {
  hello: "Roo the kangaroo waving hello",
  looking: "Roo the kangaroo looking through the class material",
  found: "Roo the kangaroo holding up a source card",
  empty: "Roo the kangaroo with an empty pouch",
  done: "Roo the kangaroo cheering",
};

function Eyes({ pose }: { pose: RooPose }) {
  if (pose === "found" || pose === "done") {
    // Happy, closed eyes.
    return (
      <g className="roo-eyes-happy" fill="none" stroke="var(--roo-ink)" strokeWidth="2.4" strokeLinecap="round">
        <path d="M47 43q4.5-5 9 0" />
        <path d="M62 43q4.5-5 9 0" />
      </g>
    );
  }
  const look = pose === "looking" ? { x: 2.2, y: -2.2 } : { x: 1.2, y: 0.4 };
  return (
    <g className="roo-eyes">
      <circle cx="51.5" cy="42" r="6" fill="#fff" />
      <circle cx="66.5" cy="42" r="6" fill="#fff" />
      <circle cx={51.5 + look.x} cy={42 + look.y} r="3.1" fill="var(--roo-ink)" />
      <circle cx={66.5 + look.x} cy={42 + look.y} r="3.1" fill="var(--roo-ink)" />
      <circle cx={52.6 + look.x} cy={40.8 + look.y} r="1" fill="#fff" />
      <circle cx={67.6 + look.x} cy={40.8 + look.y} r="1" fill="#fff" />
    </g>
  );
}

function Mouth({ pose }: { pose: RooPose }) {
  const d = {
    hello: "M62 58q4 3.5 8 0",
    looking: "M63 59h6",
    found: "M61 57q5 5.5 10 0",
    empty: "M62 60q4-3 8 0",
    done: "M61 57q5 5.5 10 0",
  }[pose];
  return <path d={d} fill="none" stroke="var(--roo-ink)" strokeWidth="2" strokeLinecap="round" />;
}

/** A source card: the green box that means "from your class". */
function SourceCard({ x, y, w = 15, h = 18, label }: { x: number; y: number; w?: number; h?: number; label?: string }) {
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} rx="2" fill="var(--roo-card)" stroke="var(--roo-card-edge)" strokeWidth="1.6" />
      {label ? (
        <text x={x + w / 2} y={y + h / 2 + 4} textAnchor="middle" fontFamily="var(--text)" fontWeight="800" fontSize="10"
              fill="var(--roo-card-edge)">{label}</text>
      ) : (
        <g stroke="var(--roo-card-edge)" strokeWidth="1.6" strokeLinecap="round">
          <path d={`M${x + 3.5} ${y + 5}h${w - 7}`} />
          <path d={`M${x + 3.5} ${y + 9}h${w - 9}`} />
        </g>
      )}
    </g>
  );
}

export function Roo({ pose = "hello", size = 120, className = "" }: { pose?: RooPose; size?: number; className?: string }) {
  const armsUp = pose === "done";
  return (
    <svg className={`roo roo-${pose} ${className}`} width={size} height={size * (140 / 130)} viewBox="0 0 130 140"
         role="img" aria-label={LABEL[pose]} focusable="false">
      {/* Thought dots while Roo is looking. */}
      {pose === "looking" && (
        <g className="roo-dots" fill="var(--roo-mute)">
          <circle cx="88" cy="22" r="2.6" />
          <circle cx="97" cy="15" r="3.4" />
          <circle cx="108" cy="7" r="4.2" />
        </g>
      )}
      {/* Wave marks beside the raised paw. */}
      {pose === "hello" && (
        <g className="roo-wave-marks" fill="none" stroke="var(--roo-mute)" strokeWidth="2" strokeLinecap="round">
          <path d="M103 38q4 6 0 12" />
          <path d="M109 35q6 9 0 18" />
        </g>
      )}

      <g className="roo-figure">
        {/* tail */}
        <path className="roo-tail" d="M42 118C26 122 12 118 5 106" fill="none" stroke="var(--roo-deep)" strokeWidth="9" strokeLinecap="round" />
        {/* feet */}
        <ellipse cx="45" cy="130" rx="17" ry="6" fill="var(--roo-deep)" />
        <ellipse cx="77" cy="130" rx="17" ry="6" fill="var(--roo-deep)" />

        <g className="roo-bob">
          {/* ears */}
          <g className="roo-ear roo-ear-l">
            <ellipse cx="50" cy="19" rx="6.5" ry="16" transform="rotate(-10 50 19)" fill="var(--roo-body)" />
            <ellipse cx="50" cy="20" rx="3" ry="11" transform="rotate(-10 50 20)" fill="var(--roo-belly)" />
          </g>
          <g className="roo-ear roo-ear-r">
            <ellipse cx="70" cy="19" rx="6.5" ry="16" transform="rotate(10 70 19)" fill="var(--roo-body)" />
            <ellipse cx="70" cy="20" rx="3" ry="11" transform="rotate(10 70 20)" fill="var(--roo-belly)" />
          </g>

          {/* body and belly */}
          <ellipse cx="61" cy="94" rx="30" ry="35" fill="var(--roo-body)" />
          <ellipse cx="61" cy="97" rx="20" ry="25" fill="var(--roo-belly)" />

          {/* what is in the pouch (drawn behind the pouch so it peeks out) */}
          {pose === "hello" || pose === "looking" ? (
            <g className="roo-card-peek"><SourceCard x={52} y={pose === "looking" ? 92 : 89} /></g>
          ) : pose === "done" ? (
            <g className="roo-card-peek"><SourceCard x={53} y={89} /></g>
          ) : null}

          {/* pouch */}
          <path d="M43 101h36v5a18 16 0 0 1-36 0Z" fill="#fff" stroke="var(--roo-deep)" strokeWidth="2" />
          <path d="M46 105.5h30" stroke="var(--roo-deep)" strokeWidth="1.6" strokeDasharray="2.6 2.2" />
          {pose === "empty" && (
            /* The honest empty pouch: a dashed outline where a card would be. */
            <rect className="roo-card-ghost" x="54" y="87" width="14" height="16" rx="2" fill="none" stroke="var(--roo-mute)"
                  strokeWidth="1.6" strokeDasharray="3 2.4" />
          )}

          {/* arms */}
          {armsUp ? (
            <>
              <g className="roo-arm roo-arm-l"><ellipse cx="34" cy="70" rx="5.5" ry="13" transform="rotate(28 34 70)" fill="var(--roo-deep)" /></g>
              <g className="roo-arm roo-arm-r"><ellipse cx="88" cy="70" rx="5.5" ry="13" transform="rotate(-28 88 70)" fill="var(--roo-deep)" /></g>
            </>
          ) : pose === "empty" ? (
            <>
              <ellipse cx="35" cy="92" rx="5.5" ry="12" transform="rotate(55 35 92)" fill="var(--roo-deep)" />
              <ellipse cx="87" cy="92" rx="5.5" ry="12" transform="rotate(-55 87 92)" fill="var(--roo-deep)" />
            </>
          ) : (
            <>
              <ellipse cx="40" cy="88" rx="5.5" ry="12" transform="rotate(-20 40 88)" fill="var(--roo-deep)" />
              {pose === "hello" ? (
                <g className="roo-arm roo-arm-wave">
                  <ellipse cx="92" cy="58" rx="5.5" ry="13" transform="rotate(-35 92 58)" fill="var(--roo-deep)" />
                </g>
              ) : pose === "found" ? (
                <g className="roo-arm roo-arm-hold">
                  <ellipse cx="90" cy="64" rx="5.5" ry="13" transform="rotate(-30 90 64)" fill="var(--roo-deep)" />
                  <g className="roo-card-up"><g transform="rotate(10 104 40)"><SourceCard x={92} y={30} w={22} h={22} label="S1" /></g></g>
                </g>
              ) : (
                <ellipse cx="82" cy="88" rx="5.5" ry="12" transform="rotate(20 82 88)" fill="var(--roo-deep)" />
              )}
            </>
          )}

          {/* head */}
          <g className={`roo-head ${pose === "looking" ? "roo-head-tilt" : ""}`}>
            <ellipse cx="59" cy="46" rx="22" ry="20" fill="var(--roo-body)" />
            <ellipse cx="67" cy="54" rx="12" ry="8.5" fill="var(--roo-belly)" />
            <ellipse cx="74.5" cy="50" rx="3.4" ry="2.5" fill="var(--roo-ink)" />
            <Eyes pose={pose} />
            <Mouth pose={pose} />
          </g>
        </g>
      </g>

      {/* Little ground lines under the cheering hop. */}
      {pose === "done" && (
        <g className="roo-ground" stroke="var(--roo-mute)" strokeWidth="2.4" strokeLinecap="round">
          <path d="M30 138h16" />
          <path d="M76 138h16" />
        </g>
      )}
    </svg>
  );
}

/** Roo with a short line beside it: the shape Roo takes in empty states, tips and milestones. */
export function RooSays({ pose, title, children, size = 96, className = "" }: {
  pose: RooPose; title?: ReactNode; children?: ReactNode; size?: number; className?: string;
}) {
  return (
    <div className={`roo-says ${className}`}>
      <Roo pose={pose} size={size} />
      {(title || children) && (
        <div className="roo-line">
          {title && <p className="roo-title">{title}</p>}
          {children && <div className="roo-body">{children}</div>}
        </div>
      )}
    </div>
  );
}

import { useId, type ReactNode } from "react";
export function Icon({ id, size = 19 }: { id: string; size?: number }) {
  const paths: Record<string, ReactNode> = {
    home: (
      <>
        <path d="m3 10 9-7 9 7v10H4V10" />
        <path d="M9 20v-7h6v7" />
      </>
    ),
    file: (
      <>
        <path d="M5 3h9l5 5v13H5z" />
        <path d="M14 3v6h5M8 13h8m-8 4h6" />
      </>
    ),
    stats: (
      <>
        <path d="M3 4v16h18M7 16v-5m5 5V6m5 10v-8" />
      </>
    ),
    server: (
      <>
        <rect x="3" y="4" width="18" height="7" rx="2" />
        <rect x="3" y="14" width="18" height="7" rx="2" />
        <path d="M6 7.5h2m-2 10h2" />
      </>
    ),
    book: (
      <>
        <path d="M12 5Q8 2 3 4v15q5-2 9 1 4-3 9-1V4q-5-2-9 1v15" />
      </>
    ),
    arrow: <path d="M4 12h16m-6-6 6 6-6 6" />,
    shield: (
      <>
        <path d="m12 2 8 4v6q0 5-8 10-8-5-8-10V6z" />
        <path d="m8 11 3 3 5-6" />
      </>
    ),
    eye: (
      <>
        <path d="M2 12q10-14 20 0-10 14-20 0Z" />
        <circle cx="12" cy="12" r="3" />
      </>
    ),
    upload: (
      <>
        <path d="M12 16V4m-5 5 5-5 5 5M4 15v5h16v-5" />
      </>
    ),
    exit: (
      <>
        <path d="M10 3H4v18h6m-2-9h13m-4-4 4 4-4 4" />
      </>
    ),
    check: <path d="m4 12 5 5L20 6" />,
    lock: (
      <>
        <rect x="5" y="10" width="14" height="11" rx="2" />
        <path d="M8 10V7a4 4 0 0 1 8 0v3" />
      </>
    ),
    download: (
      <>
        <path d="M12 3v13m-5-5 5 5 5-5M4 16v5h16v-5" />
      </>
    ),
    settings: (
      <>
        <path d="M3 6h18M3 17h18" />
        <circle cx="8" cy="6" r="3" />
        <circle cx="16" cy="17" r="3" />
      </>
    ),
  };
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {paths[id]}
    </svg>
  );
}
export function Field({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}
export function PageTitle({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <header className="title">
      <h1>{title}</h1>
      <p>{description}</p>
    </header>
  );
}
export function LinkButton({
  children,
  onClick,
  icon = "arrow",
}: {
  children: ReactNode;
  onClick: () => void;
  icon?: string;
}) {
  return (
    <button className="primary" onClick={onClick}>
      {children}
      <Icon id={icon} />
    </button>
  );
}
export function FormatSamples() {
  const id = useId();
  return (
    <svg className="illustration" viewBox="0 0 260 155" aria-hidden="true">
      <defs>
        <pattern id={id} width="12" height="12" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r="1" fill="#a5bba4" />
        </pattern>
      </defs>
      <rect width="260" height="155" fill={`url(#${id})`} />
      <g transform="translate(52 30) rotate(-8 52 50)">
        <rect
          width="110"
          height="106"
          rx="5"
          fill="#f1eedb"
          stroke="#4b6755"
          strokeWidth="1.6"
        />
        <path
          d="M18 22h50m-50 13h67m-67 13h57"
          stroke="#809184"
          strokeWidth="4"
        />
      </g>
      <g transform="translate(102 16) rotate(5 50 50)">
        <rect
          width="99"
          height="113"
          rx="5"
          fill="#fffdf3"
          stroke="#42604e"
          strokeWidth="2"
        />
        <path
          d="M14 20h40m-40 54h57m-57 12h43"
          stroke="#b1b8a6"
          strokeWidth="4"
        />
        <rect x="13" y="33" width="68" height="9" rx="2" fill="#254b3b" />
        <rect x="13" y="49" width="53" height="9" rx="2" fill="#254b3b" />
      </g>
      <circle
        cx="196"
        cy="111"
        r="23"
        fill="#c6e990"
        stroke="#36573c"
        strokeWidth="2"
      />
      <path
        d="m185 111 8 8 14-17"
        stroke="#254b3b"
        fill="none"
        strokeWidth="3"
      />
    </svg>
  );
}

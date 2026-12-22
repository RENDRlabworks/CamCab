import type { Template } from "@/lib/catalogue";

/** Line drawings of the five templates, on one 36 by 28 grid. */
const DRAWING: Record<Template, React.ReactNode> = {
  slr: (
    <>
      <path d="M3 24V11.5A1.5 1.5 0 0 1 4.500 10H12l2.500-5h7L24 10h7.500A1.500 1.500 0 0 1 33 11.500V24z" />
      <circle cx="18" cy="16.500" r="5" />
      <path d="M6.500 10V8h3" />
    </>
  ),
  rangefinder: (
    <>
      <rect x="3" y="8" width="30" height="16" rx="4.500" />
      <circle cx="17" cy="17.500" r="4" />
      <path d="M25 11.500h4M16 11.500h3" />
      <path d="M7 8V6h4v2" />
    </>
  ),
  tlr: (
    <>
      <path d="M11 9 10 3h16l-1 6" />
      <rect x="9" y="9" width="18" height="16" rx="1.500" />
      <circle cx="18" cy="13.250" r="2.250" />
      <circle cx="18" cy="20" r="2.750" />
      <path d="M27 15v4" strokeWidth="2.600" />
    </>
  ),
  "point-and-shoot": (
    <>
      <rect x="4" y="7.500" width="28" height="16.500" rx="5" />
      <circle cx="19" cy="17" r="4" />
      <path d="M25.500 11.500h2.500M9.500 12v7" />
      <path d="M9 7.500V6h3.500v1.500" />
    </>
  ),
  lens: (
    <>
      <path d="M10 5h16v5H10zM11 10h14v8H11zM10.500 18h15v5h-15z" />
      <path d="M15 10v8M18 10v8M21 10v8" />
    </>
  ),
};

export function TypeIcon({ template }: { template: Template }) {
  return (
    <svg
      aria-hidden
      viewBox="0 0 36 28"
      className="h-7 w-9"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      {DRAWING[template]}
    </svg>
  );
}

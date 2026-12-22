"use client";

import { Loader2, type LucideIcon } from "lucide-react";
import {
  useEffect,
  useRef,
  useState,
  type ButtonHTMLAttributes,
  type ComponentProps,
  type ReactNode,
  type RefObject,
} from "react";

type Tone = "accent" | "quiet" | "danger";

const TONE: Record<Tone, string> = {
  accent: "bg-accent text-on-accent shadow-glow active:bg-accent-strong",
  quiet: "border border-border bg-raised text-foreground active:brightness-110",
  danger: "border border-border bg-transparent text-danger active:bg-raised",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  tone?: Tone;
  icon?: LucideIcon;
  busy?: boolean;
}

export function Button({ tone = "quiet", icon: Icon, busy = false, className = "", children, disabled, ...rest }: ButtonProps) {
  return (
    <button
      type="button"
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      className={`inline-flex h-12 items-center justify-center gap-2 rounded-md px-4 text-[15px] font-semibold transition-[background-color,filter,transform,opacity] duration-150 active:scale-[0.985] disabled:opacity-45 disabled:shadow-none ${TONE[tone]} ${className}`}
      {...rest}
    >
      {busy ? (
        <Loader2 aria-hidden size={18} strokeWidth={2.2} className="animate-spin" />
      ) : (
        Icon && <Icon aria-hidden size={18} strokeWidth={2.2} />
      )}
      {children}
    </button>
  );
}

interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  icon: LucideIcon;
  label: string;
}

export function IconButton({ icon: Icon, label, className = "", ...rest }: IconButtonProps) {
  return (
    <button
      type="button"
      aria-label={label}
      className={`grid size-11 shrink-0 place-items-center rounded-md text-foreground transition-colors duration-150 active:bg-raised ${className}`}
      {...rest}
    >
      <Icon aria-hidden size={20} strokeWidth={2} />
    </button>
  );
}

interface FieldProps extends ComponentProps<"input"> {
  label: string;
  error?: string;
}

/** Inputs are 16px so iOS does not zoom the page when one gets focus. */
export function Field({ label, error, id, className = "", ...rest }: FieldProps) {
  return (
    <div className="min-w-0">
      <label htmlFor={id} className="mb-1.5 block text-[13px] font-medium text-muted">
        {label}
      </label>
      <input
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`h-11 w-full rounded-md border bg-field px-3 text-base text-foreground outline-none transition-colors placeholder:text-muted/70 focus:border-accent ${error ? "border-accent" : "border-border"} ${className}`}
        {...rest}
      />
      {error && (
        <p id={`${id}-error`} className="mt-1.5 text-[13px] text-danger">
          {error}
        </p>
      )}
    </div>
  );
}

/** Keeps showing the last value while a panel slides away. The value must keep its identity between renders. */
export function useLast<T>(value: T | null | undefined): T | null {
  const [last, setLast] = useState<T | null>(value ?? null);
  if (value !== null && value !== undefined && value !== last) setLast(value);
  return value ?? last;
}

/** Moves focus into a panel when it opens and back to where it was when it closes. */
export function usePanelFocus(ref: RefObject<HTMLElement | null>, open: boolean) {
  const from = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (!open) return;
    from.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    ref.current?.focus({ preventScroll: true });
    return () => {
      const back = from.current;
      // Runs after the panel below is interactive again
      requestAnimationFrame(() => {
        if (back?.isConnected && document.activeElement === document.body) back.focus({ preventScroll: true });
      });
    };
  }, [ref, open]);
}

export function Notice({ children, tone = "muted" }: { children: ReactNode; tone?: "muted" | "danger" }) {
  return <p className={`text-[13px] leading-snug ${tone === "danger" ? "text-danger" : "text-muted"}`}>{children}</p>;
}

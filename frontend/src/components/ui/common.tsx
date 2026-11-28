import type { ReactNode } from 'react'
import { CircleCheck, CheckCheck, Clock3, TriangleAlert } from 'lucide-react'

export type Tone = 'ok' | 'warn' | 'danger' | 'neutral'

export function Pill({ children, tone = 'neutral' }: { children: ReactNode; tone?: Tone }) {
  const Icon = tone === 'ok' ? CircleCheck : tone === 'neutral' ? CheckCheck : tone === 'warn' ? Clock3 : TriangleAlert
  return (
    <span className={`pill pill-${tone}`}>
      <Icon size={14} />
      {children}
    </span>
  )
}

export function Button({
  children,
  onClick,
  primary = false,
  className = '',
  disabled = false,
  type = 'button',
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { primary?: boolean }) {
  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-[10px] border px-4 font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
        primary
          ? 'border-[var(--accent)] bg-[var(--accent)] text-white hover:bg-[#0B5444]'
          : 'border-[var(--border)] bg-white hover:bg-[#F6F7F8]'
      } ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}

export function PageTitle({ title, note }: { title: string; note: string }) {
  return (
    <div className="mb-7">
      <h1>{title}</h1>
      <p className="mt-2 leading-6 text-[var(--text-2)]">{note}</p>
    </div>
  )
}

export function StateCard({
  title,
  note,
  action,
  onAction,
}: {
  title: string
  note: string
  action: string
  onAction: () => void
}) {
  return (
    <section className="card p-6" role="status">
      <TriangleAlert className="mb-4 text-[var(--warn)]" />
      <h1>{title}</h1>
      <p className="mb-6 mt-3 leading-6 text-[var(--text-2)]">{note}</p>
      <Button primary onClick={onAction}>
        {action}
      </Button>
    </section>
  )
}

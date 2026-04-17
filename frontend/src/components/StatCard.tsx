import clsx from "clsx";

interface StatCardProps {
  label: string;
  value: string;
  sub?: string;
  color?: "green" | "red" | "blue" | "gold";
  icon?: React.ReactNode;
}

const colorMap = {
  green: "text-brand-500",
  red:   "text-red-500",
  blue:  "text-blue-500",
  gold:  "text-amber-500",
};

export default function StatCard({ label, value, sub, color = "green", icon }: StatCardProps) {
  return (
    <div className="card card-hover animate-slide-in-up">
      <div className="flex items-start justify-between mb-3">
        <p className="text-sm text-[var(--muted)] font-medium">{label}</p>
        {icon && <div className="text-[var(--muted)]">{icon}</div>}
      </div>
      <p className={clsx("text-3xl font-bold tabular-nums", colorMap[color])}>{value}</p>
      {sub && <p className="text-xs text-[var(--muted)] mt-1">{sub}</p>}
    </div>
  );
}

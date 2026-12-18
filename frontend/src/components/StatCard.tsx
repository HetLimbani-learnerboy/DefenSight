type Props = {
  label: string;
  value: number | string;
  hint: string;
  tone?: "" | "cyan" | "amber" | "green" | "red";
};

export default function StatCard({ label, value, hint, tone = "" }: Props) {
  return <article className="stat-card">
    <small>{label}</small>
    <strong className={tone}>{value}</strong>
    <small>{hint}</small>
  </article>;
}

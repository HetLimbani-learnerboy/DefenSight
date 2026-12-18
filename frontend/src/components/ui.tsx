import type { ReactNode } from "react";
import { ArrowRight } from "lucide-react";

export function Panel({ title, children }: { title: string; children: ReactNode }) {
  return <section className="panel"><h2>{title}</h2>{children}</section>;
}

export function Action({ href, children, primary = false }: {
  href: string; children: ReactNode; primary?: boolean;
}) {
  return <a className={primary ? "action primary" : "action"} href={href}>
    {children}<ArrowRight size={16} aria-hidden />
  </a>;
}

export function Row({ label, detail, children }: {
  label: string; detail?: string; children?: ReactNode;
}) {
  return <div className="info-row">
    <div><b>{label}</b><small>{detail}</small></div>{children}
  </div>;
}

export function PageHeading({ title, subtitle, children }: {
  title: string; subtitle?: string; children?: ReactNode;
}) {
  return <div className="page-heading">
    <div><h1>{title}</h1><small>{subtitle}</small></div>{children}
  </div>;
}

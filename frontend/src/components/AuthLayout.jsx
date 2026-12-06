import { BadgeCheck, FileScan, Gauge, ShieldCheck } from "lucide-react";
import ThemeToggle from "./ThemeToggle";
import { Logo } from "./ui";

const POINTS = [
  { icon: FileScan, text: "Reads PDFs, Word files and photos of printed pages" },
  { icon: ShieldCheck, text: "Every quoted clause is checked against your document" },
  { icon: Gauge, text: "A risk score you can explain, not a guess" },
];

/** Split screen used by sign-in, sign-up and password pages. */
export default function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
      {/* Brand panel */}
      <aside className="relative hidden overflow-hidden bg-[#0d1430] p-12 text-[#eef1fa] lg:flex lg:flex-col">
        <div aria-hidden className="absolute inset-0 opacity-90"
             style={{ background: "radial-gradient(40rem 30rem at 10% 10%, rgba(120,146,255,.35), transparent 60%), radial-gradient(32rem 26rem at 90% 90%, rgba(229,192,123,.28), transparent 60%)" }} />
        <div aria-hidden className="absolute inset-0 opacity-[0.07]"
             style={{ backgroundImage: "linear-gradient(#fff 1px, transparent 1px), linear-gradient(90deg, #fff 1px, transparent 1px)", backgroundSize: "44px 44px" }} />

        <div className="relative">
          <Logo inverted />
        </div>

        <div className="relative my-auto max-w-md">
          <h2 className="font-serif text-4xl font-bold leading-tight">
            Know what you’re signing, <span className="bg-linear-to-r from-[#a9bcff] to-[#e5c07b] bg-clip-text text-transparent">before you sign it.</span>
          </h2>
          <ul className="mt-10 space-y-5">
            {POINTS.map(({ icon: Icon, text }) => (
              <li key={text} className="flex items-center gap-4">
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-white/10 ring-1 ring-white/15">
                  <Icon className="h-5 w-5" aria-hidden />
                </span>
                <span className="text-[#eef1fa]/85">{text}</span>
              </li>
            ))}
          </ul>

          {/* floating sample finding */}
          <div className="mt-12 animate-float rounded-2xl border border-white/15 bg-white/[0.07] p-5 shadow-2xl backdrop-blur-md">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider">
              <span className="rounded-full bg-red-500/20 px-2 py-0.5 text-red-200">High</span>
              <span className="text-[#eef1fa]/60">Termination</span>
              <span className="ml-auto flex items-center gap-1 normal-case tracking-normal text-emerald-300">
                <BadgeCheck className="h-3.5 w-3.5" aria-hidden /> Found in document
              </span>
            </div>
            <p className="mt-3 font-serif text-[#eef1fa]/90">“The Provider may terminate this Agreement at any time without notice.”</p>
          </div>
        </div>

        <p className="relative text-xs text-[#eef1fa]/50">Legal Lense is an AI assistant, not a lawyer.</p>
      </aside>

      {/* Form side */}
      <main className="relative flex flex-col px-5 py-6 sm:px-10">
        <div className="flex items-center justify-between">
          <div className="lg:invisible"><Logo /></div>
          <ThemeToggle />
        </div>
        <div className="mx-auto my-auto w-full max-w-md animate-fade-up py-10">
          <h1 className="font-serif text-3xl font-bold tracking-tight sm:text-4xl">{title}</h1>
          {subtitle && <p className="mt-2 text-ink/65">{subtitle}</p>}
          <div className="mt-8">{children}</div>
          {footer && <div className="mt-8 text-center text-sm text-ink/65">{footer}</div>}
        </div>
      </main>
    </div>
  );
}

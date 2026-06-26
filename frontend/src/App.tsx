import { NavLink, Outlet } from "react-router-dom";
import { BrainCircuit, GitPullRequestArrow, Home, MessageSquareText, Network } from "lucide-react";

const nav = [
  { to: "/", label: "Dashboard", icon: Home },
  { to: "/memories", label: "Memory Feed", icon: BrainCircuit },
  { to: "/conflicts", label: "Conflict Inbox", icon: GitPullRequestArrow },
  { to: "/ask", label: "Ask ForkMind", icon: MessageSquareText },
  { to: "/graph", label: "Memory Graph", icon: Network }
];

export function App() {
  return (
    <div className="min-h-screen bg-ink text-slate-100">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-line bg-[#0e1526] px-4 py-5 lg:block">
        <div className="mb-8 flex items-center gap-3">
          <div className="grid size-10 place-items-center rounded bg-mint/15 text-mint">
            <BrainCircuit size={22} />
          </div>
          <div>
            <h1 className="text-lg font-semibold tracking-normal">ForkMind</h1>
            <p className="text-xs text-slate-400">Memory governance</p>
          </div>
        </div>
        <nav className="space-y-1">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                [
                  "flex items-center gap-3 rounded px-3 py-2 text-sm transition",
                  isActive ? "bg-sky/15 text-sky" : "text-slate-300 hover:bg-white/5 hover:text-white"
                ].join(" ")
              }
            >
              <item.icon size={17} />
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 border-b border-line bg-ink/90 px-4 py-3 backdrop-blur lg:hidden">
          <div className="mb-3 flex items-center gap-2">
            <BrainCircuit className="text-mint" size={22} />
            <span className="font-semibold">ForkMind</span>
          </div>
          <nav className="grid grid-cols-5 gap-1">
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  [
                    "grid place-items-center rounded py-2",
                    isActive ? "bg-sky/15 text-sky" : "text-slate-400"
                  ].join(" ")
                }
                title={item.label}
              >
                <item.icon size={18} />
              </NavLink>
            ))}
          </nav>
        </header>
        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}


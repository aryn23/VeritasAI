import { NavLink } from 'react-router-dom'

const navItems = [
  { to: '/', label: 'Verify' },
  { to: '/history', label: 'History' },
  { to: '/analytics', label: 'Benchmarks' },
]

export default function Navbar() {
  return (
    <header className="border-b border-[#DFDDD4] bg-[#FAF9F6]">
      <div className="mx-auto flex max-w-6xl items-baseline justify-between gap-6 px-5 py-5 sm:px-8">
        <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
          <NavLink
            to="/"
            className="font-serif text-2xl font-medium tracking-[-0.03em] text-[#121814] transition-opacity duration-150 ease-out hover:opacity-75"
          >
            VeritasAI
          </NavLink>
          <span className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#657268]">
            Claim Verification Desk
          </span>
        </div>

        <nav aria-label="Primary" className="flex items-center gap-6">
          {navItems.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `border-b-2 pb-1 text-sm font-medium transition-colors duration-150 ease-out ${
                  isActive
                    ? 'border-[#1F4A36] text-[#1F4A36]'
                    : 'border-transparent text-[#3E4A42] hover:border-[#9CA8A0] hover:text-[#121814]'
                }`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  )
}

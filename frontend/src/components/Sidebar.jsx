
import { Compass, X } from 'lucide-react'
import { Link, NavLink } from 'react-router-dom'

import { navigation } from '../constants/navigation'

function Sidebar({ isOpen, onClose }) {
  return (
    <>
      {isOpen && (
        <button
          type="button"
          aria-label="Close navigation"
          className="fixed inset-0 z-40 bg-slate-900/40 lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        id="app-sidebar"
        className={`
          fixed inset-y-0 left-0 z-50
          flex w-64 flex-col border-r border-slate-200
          bg-white transition-transform duration-200
          lg:visible lg:translate-x-0
          ${isOpen
            ? 'visible translate-x-0'
            : 'invisible -translate-x-full'}
        `}
      >
        <div className="flex h-20 items-center justify-between px-5">

          <Link
            to="/"
            onClick={onClose}
            className="flex items-center gap-3"
          >
            <div className="rounded-xl bg-teal-700 p-2.5 text-white">
              <Compass size={25} />
            </div>

            <div>
              <h1 className="font-bold text-slate-900">
                TripSense AI
              </h1>
              <p className="text-xs text-slate-500">
                Smart Travel Planner
              </p>
            </div>
          </Link>

          <button
            type="button"
            aria-label="Close sidebar"
            onClick={onClose}
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden"
          >
            <X size={20} />
          </button>

        </div>

        <nav
          aria-label="Main navigation"
          className="flex-1 overflow-y-auto px-3 py-5"
        >
          <p className="mb-3 px-3 text-xs font-semibold tracking-wider text-slate-500">
            WORKSPACE
          </p>

          <div className="space-y-1">
            {navigation.map((item) => {
              const Icon = item.icon

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === '/'}
                  onClick={onClose}
                  className={({ isActive }) => `
                    flex items-center gap-3 rounded-lg
                    px-3 py-3 text-sm font-medium
                    transition-colors
                    ${isActive
                      ? 'bg-teal-50 text-teal-800'
                      : 'text-slate-600 hover:bg-slate-100'}
                  `}
                >
                  <Icon size={20} />
                  {item.label}
                </NavLink>
              )
            })}
          </div>
        </nav>

        <div className="border-t border-slate-200 p-5">
          <p className="text-xs font-medium text-slate-600">
            TripSense AI v1.0
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Personalized travel planning
          </p>
        </div>

      </aside>
    </>
  )
}

export default Sidebar


import { Menu } from 'lucide-react'
import { useLocation } from 'react-router-dom'

import { navigation } from '../constants/navigation'
import BackendStatus from './BackendStatus'

function Navbar({
  onMenuClick,
  isSidebarOpen,
}) {
  const location = useLocation()

  const currentPage = navigation.find(
    (item) => item.path === location.pathname
  )

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-2 border-b border-slate-200 bg-white px-3 sm:px-6">

      <div className="flex min-w-0 items-center gap-2">

        <button
          type="button"
          aria-label="Open navigation"
          aria-expanded={isSidebarOpen}
          aria-controls="app-sidebar"
          onClick={onMenuClick}
          className="shrink-0 rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
        >
          <Menu size={23} />
        </button>

        <h2 className="truncate text-sm font-semibold text-slate-800 sm:text-base">
          {currentPage?.label || 'Page not found'}
        </h2>

      </div>

      <div className="shrink-0">
        <BackendStatus />
      </div>

    </header>
  )
}

export default Navbar

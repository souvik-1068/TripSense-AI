
import {
  useState,
  useEffect,
  Suspense,
} from 'react'

import {
  Outlet,
  useLocation,
} from 'react-router-dom'

import Sidebar from '../components/Sidebar'
import Navbar from '../components/Navbar'
import LoadingSpinner from '../components/LoadingSpinner'

function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const { pathname } = useLocation()

  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key === 'Escape') {
        setSidebarOpen(false)
      }
    }

    window.addEventListener('keydown', handleKeyDown)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  return (
    <div className="min-h-screen bg-slate-50">

      <a
        href="#main-content"
        className="fixed left-4 top-4 z-[100] -translate-y-32 rounded-lg bg-teal-700 px-4 py-3 font-medium text-white focus:translate-y-0"
      >
        Skip to main content
      </a>

      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="min-w-0 lg:pl-64">

        <Navbar
          onMenuClick={() => setSidebarOpen(true)}
        />

        <main
          id="main-content"
          tabIndex={-1}
          className="mx-auto min-w-0 max-w-7xl p-4 sm:p-6 lg:p-8"
        >
          <Suspense
            fallback={
              <LoadingSpinner message="Loading page..." />
            }
          >
            <Outlet />
          </Suspense>
        </main>

      </div>
    </div>
  )
}

export default AppLayout

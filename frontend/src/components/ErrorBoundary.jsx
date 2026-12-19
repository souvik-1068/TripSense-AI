
import { Component } from 'react'
import { AlertTriangle, RefreshCw } from 'lucide-react'

class ErrorBoundary extends Component {
  constructor(props) {
    super(props)

    this.state = {
      hasError: false,
    }
  }

  static getDerivedStateFromError() {
    return {
      hasError: true,
    }
  }

  componentDidCatch(error, errorInfo) {
    if (import.meta.env.DEV) {
      console.error(
        'TripSense rendering error:',
        error,
        errorInfo
      )
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div
          role="alert"
          className="flex min-h-screen items-center justify-center bg-slate-50 p-5"
        >
          <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center">

            <AlertTriangle
              size={40}
              className="mx-auto text-amber-600"
            />

            <h1 className="mt-5 text-2xl font-bold text-slate-900">
              Something went wrong
            </h1>

            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              TripSense AI encountered an unexpected
              display error. Reload the application
              to try again.
            </p>

            <button
              type="button"
              onClick={() => window.location.reload()}
              className="mt-6 inline-flex items-center justify-center gap-2 rounded-lg bg-teal-700 px-5 py-3 font-medium text-white hover:bg-teal-800"
            >
              <RefreshCw size={18} />
              Reload application
            </button>

          </div>
        </div>
      )
    }

    return this.props.children
  }
}

export default ErrorBoundary

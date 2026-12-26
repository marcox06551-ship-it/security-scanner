import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import ProtectedRoute from '../components/ProtectedRoute'
import TargetForm from '../features/targets/TargetForm'

function AddTargetContent() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <Link
        to="/targets"
        className="mb-4 inline-flex items-center gap-1.5 text-xs text-zinc-400 hover:text-brand-300"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
        Back to targets
      </Link>
      <header className="mb-6">
        <h1 className="font-display text-2xl font-bold text-white sm:text-3xl">Add Target</h1>
        <p className="mt-1 text-sm text-[#A1A1AA]">
          Strict URL validation runs before anything is stored. No network request is made to the target.
        </p>
      </header>
      <TargetForm />
    </div>
  )
}

export default function AddTargetPage() {
  return (
    <ProtectedRoute>
      <AddTargetContent />
    </ProtectedRoute>
  )
}

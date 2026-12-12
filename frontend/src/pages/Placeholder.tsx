import { PageTitle } from '../components/ui'

/** A screen that a later phase fills in (frontend/docs/frontend-phases.md). */
export default function Placeholder({ title, phase, what }: { title: string; phase: string; what: string }) {
  return (
    <>
      <PageTitle>{title}</PageTitle>
      <p className="text-gray-600">
        {what} <span className="text-gray-400">(dibangun di {phase})</span>
      </p>
    </>
  )
}

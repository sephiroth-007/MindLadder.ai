export default function SkeletonCard() {
  return (
    <div className="card skeleton" aria-busy="true" aria-label="Loading">
      <div className="sk sk-img" /><div className="sk sk-line" /><div className="sk sk-line short" />
      <div className="sk-row"><div className="sk sk-chip" /><div className="sk sk-chip" /><div className="sk sk-chip" /></div>
    </div>
  )
}

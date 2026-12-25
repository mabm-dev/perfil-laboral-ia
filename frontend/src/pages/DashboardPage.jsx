import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Navbar from '../components/Navbar'
import { apiGet } from '../api'

const STATUS_LABELS = {
  saved: 'Guardadas',
  applied: 'Postuladas',
  interview: 'Entrevista',
  offer: 'Ofertas',
  rejected: 'Descartadas',
}

function formatUsd(value) {
  if (value === null || value === undefined) return '—'
  return `$${Number(value).toFixed(4)}`
}

function DashboardPage() {
  const navigate = useNavigate()
  const [user, setUser] = useState(null)
  const [stats, setStats] = useState(null)
  const [aiUsage, setAiUsage] = useState(null)

  useEffect(() => {
    async function loadDashboard() {
      try {
        const [userData, statsData, usageData] = await Promise.all([
          apiGet('/me'),
          apiGet('/stats'),
          apiGet('/ai-usage').catch(() => null),
        ])
        setUser(userData)
        setStats(statsData)
        setAiUsage(usageData)
      } catch {
        localStorage.removeItem('token')
        navigate('/')
      }
    }

    loadDashboard()
  }, [navigate])

  return (
    <>
      <Navbar />
      <main className="page-container">
        <div className="page-header">
          <h1>Mi panel</h1>
          {user && <p className="muted">Hola, {user.name}</p>}
        </div>

        {stats && (
          <section className="metrics-grid">
            <div className="metric-card">
              <span className="metric-value">{stats.cvs_count}</span>
              <span className="metric-label">CVs subidos</span>
            </div>
            <div className="metric-card">
              <span className="metric-value">{stats.offers_count}</span>
              <span className="metric-label">Ofertas guardadas</span>
            </div>
            <div className="metric-card">
              <span className="metric-value">{stats.analyses_count}</span>
              <span className="metric-label">Análisis</span>
            </div>
            <div className="metric-card">
              <span className="metric-value">
                {stats.average_match !== null ? `${stats.average_match}%` : '—'}
              </span>
              <span className="metric-label">Media compatibilidad</span>
            </div>
          </section>
        )}

        {aiUsage && aiUsage.available && (
          <section className="card">
            <p className="analysis-subtitle">
              Consumo DeepSeek ({aiUsage.model ?? 'OpenRouter'})
            </p>
            <div className="skills-row">
              <span className="status-pill">Hoy: {formatUsd(aiUsage.usage_daily)}</span>
              <span className="status-pill">Total clave: {formatUsd(aiUsage.usage_total)}</span>
              {aiUsage.limit_remaining !== null && (
                <span className="status-pill">Restante: {formatUsd(aiUsage.limit_remaining)}</span>
              )}
            </div>
          </section>
        )}

        {stats && (
          <section className="card">
            <p className="analysis-subtitle">Estado de tus candidaturas</p>
            <div className="skills-row">
              {Object.entries(STATUS_LABELS).map(([key, label]) => (
                <span key={key} className={`status-pill status-${key}`}>
                  {label}: {stats.offers_by_status?.[key] ?? 0}
                </span>
              ))}
            </div>
          </section>
        )}
      </main>
    </>
  )
}

export default DashboardPage

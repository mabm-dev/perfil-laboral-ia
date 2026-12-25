import { useEffect, useState } from 'react'
import Navbar from '../components/Navbar'
import TextField from '../components/TextField'
import { apiDelete, apiGet, apiPatch, apiPost } from '../api'

const STATUS_LABELS = {
  saved: 'Guardada',
  applied: 'Postulada',
  interview: 'Entrevista',
  offer: 'Oferta recibida',
  rejected: 'Descartada',
}

function getDaysSince(dateStr) {
  if (!dateStr) return null
  const parsed = new Date(`${dateStr}T00:00:00`)
  if (Number.isNaN(parsed.getTime())) return null
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return Math.max(0, Math.floor((today - parsed) / 86400000))
}

function OffersPage() {
  const [offers, setOffers] = useState([])
  const [title, setTitle] = useState('')
  const [company, setCompany] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState('')
  const [savingId, setSavingId] = useState(null)

  const [searchText, setSearchText] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')

  const [externalQuery, setExternalQuery] = useState('')
  const [externalSource, setExternalSource] = useState('all')
  const [externalResults, setExternalResults] = useState([])
  const [searchingExternal, setSearchingExternal] = useState(false)
  const [importingId, setImportingId] = useState(null)

  useEffect(() => {
    async function loadOffers() {
      try {
        const data = await apiGet('/offers')
        setOffers(data)
      } catch (err) {
        setError(err.message)
      }
    }
    loadOffers()
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    try {
      const nueva = await apiPost('/offers', { title, company, description })
      setOffers([nueva, ...offers])
      setTitle('')
      setCompany('')
      setDescription('')
    } catch (err) {
      setError(err.message)
    }
  }

  function updateLocalOffer(id, changes) {
    setOffers((current) =>
      current.map((offer) => (offer.id === id ? { ...offer, ...changes } : offer))
    )
  }

  async function handleSaveTracking(offer) {
    setError('')
    setSavingId(offer.id)
    try {
      const updated = await apiPatch(`/offers/${offer.id}`, {
        status: offer.status ?? 'saved',
        notes: offer.notes ?? '',
        applied_at: offer.applied_at || null,
      })
      updateLocalOffer(offer.id, updated)
    } catch (err) {
      setError(err.message)
    } finally {
      setSavingId(null)
    }
  }

  async function handleDelete(id) {
    setError('')
    try {
      await apiDelete(`/offers/${id}`)
      setOffers((current) => current.filter((offer) => offer.id !== id))
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleExternalSearch(event) {
    event.preventDefault()
    setError('')
    setSearchingExternal(true)
    try {
      const q = encodeURIComponent(externalQuery.trim())
      const data = await apiGet(`/job-search?q=${q}&source=${externalSource}`)
      setExternalResults(data.results ?? [])
    } catch (err) {
      setError(err.message)
    } finally {
      setSearchingExternal(false)
    }
  }

  async function handleImportJob(job) {
    setError('')
    setImportingId(job.id)
    try {
      const notes = job.url ? `Fuente: ${job.source} — ${job.url}` : `Fuente: ${job.source}`
      const saved = await apiPost('/offers', {
        title: job.title,
        company: job.company || null,
        description: job.description || job.title,
        status: 'saved',
        notes,
      })
      setOffers((current) => [saved, ...current])
    } catch (err) {
      setError(err.message)
    } finally {
      setImportingId(null)
    }
  }

  const filteredOffers = offers.filter((offer) => {
    const matchesStatus = statusFilter === 'all' || (offer.status ?? 'saved') === statusFilter
    const needle = searchText.trim().toLowerCase()
    const matchesText =
      needle === '' ||
      `${offer.title} ${offer.company ?? ''} ${offer.notes ?? ''}`.toLowerCase().includes(needle)
    return matchesStatus && matchesText
  })

  return (
    <>
      <Navbar />
      <main className="page-container">
        <div className="page-header">
          <h1>Mis ofertas y candidaturas</h1>
          <p className="muted">Guarda ofertas manualmente o importa desde la API pública de Arbeitnow.</p>
        </div>

        <section className="card form-stack">
          <p className="analysis-subtitle">Buscar ofertas públicas (Arbeitnow + Remotive)</p>
          <form className="inline-form" onSubmit={handleExternalSearch}>
            <input
              type="text"
              value={externalQuery}
              onChange={(e) => setExternalQuery(e.target.value)}
              placeholder="Ej. Laravel, React, Python, Remote..."
            />
            <select
              value={externalSource}
              onChange={(e) => setExternalSource(e.target.value)}
              aria-label="Fuente de ofertas"
            >
              <option value="all">Todas</option>
              <option value="arbeitnow">Arbeitnow</option>
              <option value="remotive">Remotive</option>
            </select>
            <button type="submit" disabled={searchingExternal}>
              {searchingExternal ? 'Buscando...' : 'Buscar'}
            </button>
          </form>

          {externalResults.length > 0 && (
            <ul className="offers-list">
              {externalResults.map((job) => (
                <li key={job.id} className="external-job-item">
                  <div className="analysis-header">
                    <div>
                      <strong>{job.title}</strong>
                      {job.company && <span> — {job.company}</span>}
                      <p className="analysis-meta">
                        {job.location || 'Sin ubicación'}
                        {job.remote ? ' · Remoto' : ''} · Fuente: {job.source}
                      </p>
                    </div>
                    <div className="tracking-actions">
                      {job.url && (
                        <a
                          href={job.url}
                          target="_blank"
                          rel="noreferrer"
                          className="link-button"
                        >
                          Ver original
                        </a>
                      )}
                      <button
                        type="button"
                        disabled={importingId === job.id}
                        onClick={() => handleImportJob(job)}
                      >
                        {importingId === job.id ? 'Importando...' : 'Guardar'}
                      </button>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <form className="card form-stack" onSubmit={handleSubmit}>
          <p className="analysis-subtitle">Añadir oferta manualmente</p>
          <TextField label="Puesto" type="text" value={title} onChange={setTitle} />
          <TextField
            label="Empresa (opcional)"
            type="text"
            value={company}
            onChange={setCompany}
            required={false}
          />
          <label>
            Texto de la oferta
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={5}
              required
            />
          </label>
          {error && <p className="error">{error}</p>}
          <button type="submit">Guardar oferta</button>
        </form>

        <section className="card filter-bar">
          <input
            type="text"
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Filtrar por puesto, empresa o nota..."
          />
          <div className="skills-row">
            <button
              type="button"
              className={statusFilter === 'all' ? 'chip chip-active' : 'chip'}
              onClick={() => setStatusFilter('all')}
            >
              Todas ({offers.length})
            </button>
            {Object.entries(STATUS_LABELS).map(([value, label]) => (
              <button
                key={value}
                type="button"
                className={statusFilter === value ? 'chip chip-active' : 'chip'}
                onClick={() => setStatusFilter(value)}
              >
                {label}
              </button>
            ))}
          </div>
        </section>

        <ul className="offers-list">
          {filteredOffers.map((offer) => {
            const daysSince = getDaysSince(offer.applied_at)
            const needsFollowUp = (offer.status ?? 'saved') === 'applied' && daysSince !== null && daysSince >= 7

            return (
              <li key={offer.id} className="card analysis-card">
                <div className="analysis-header">
                  <div>
                    <strong>{offer.title}</strong>
                    {offer.company && <span> — {offer.company}</span>}
                    {offer.applied_at && (
                      <p className="analysis-meta">
                        Postulada el {offer.applied_at}
                        {daysSince !== null ? ` (hace ${daysSince} ${daysSince === 1 ? 'día' : 'días'})` : ''}
                      </p>
                    )}
                  </div>
                  <div className="skills-row">
                    {needsFollowUp && (
                      <span className="status-pill status-interview">Sin respuesta ({daysSince}d)</span>
                    )}
                    <span className={`status-pill status-${offer.status ?? 'saved'}`}>
                      {STATUS_LABELS[offer.status] ?? 'Guardada'}
                    </span>
                  </div>
                </div>

                <div className="tracking-controls">
                  <label>
                    Estado
                    <select
                      value={offer.status ?? 'saved'}
                      onChange={(e) => updateLocalOffer(offer.id, { status: e.target.value })}
                    >
                      {Object.entries(STATUS_LABELS).map(([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Fecha de postulación
                    <input
                      type="date"
                      value={offer.applied_at ?? ''}
                      onChange={(e) => updateLocalOffer(offer.id, { applied_at: e.target.value })}
                    />
                  </label>

                  <label>
                    Notas de seguimiento
                    <textarea
                      rows={2}
                      value={offer.notes ?? ''}
                      onChange={(e) => updateLocalOffer(offer.id, { notes: e.target.value })}
                      placeholder="Fecha de envío, contacto, próximos pasos..."
                    />
                  </label>

                  <div className="tracking-actions">
                    <button
                      type="button"
                      onClick={() => handleSaveTracking(offer)}
                      disabled={savingId === offer.id}
                    >
                      {savingId === offer.id ? 'Guardando...' : 'Guardar seguimiento'}
                    </button>
                    <button
                      type="button"
                      className="btn-danger"
                      onClick={() => handleDelete(offer.id)}
                    >
                      Eliminar
                    </button>
                  </div>
                </div>
              </li>
            )
          })}
        </ul>
      </main>
    </>
  )
}

export default OffersPage

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import TextField from '../components/TextField'
import { apiDelete, apiGet, apiPatch, apiPost } from '../api'

const STATUS_LABELS = {
  saved: 'Guardada',
  applied: 'Postulada',
  interview: 'Entrevista',
  offer: 'Oferta recibida',
  rejected: 'Descartada',
}

function OffersPage() {
  const [offers, setOffers] = useState([])
  const [title, setTitle] = useState('')
  const [company, setCompany] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState('')
  const [savingId, setSavingId] = useState(null)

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

  return (
    <main className="offers-page analyses-page">
      <h1>Mis ofertas y candidaturas</h1>

      <form className="login-form analysis-form" onSubmit={handleSubmit}>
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

      <ul className="offers-list">
        {offers.map((offer) => (
          <li key={offer.id} className="analysis-card">
            <div className="analysis-header">
              <div>
                <strong>{offer.title}</strong>
                {offer.company && <span> — {offer.company}</span>}
              </div>
              <span className="status-pill">{STATUS_LABELS[offer.status] ?? 'Guardada'}</span>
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
        ))}
      </ul>

      <Link to="/dashboard">Volver al panel</Link>
    </main>
  )
}

export default OffersPage

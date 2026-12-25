import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiDelete, apiGet, apiPost } from '../api'

function AnalysesPage() {
  const [cvs, setCvs] = useState([])
  const [offers, setOffers] = useState([])
  const [analyses, setAnalyses] = useState([])
  const [cvId, setCvId] = useState('')
  const [offerId, setOfferId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [generatedDocs, setGeneratedDocs] = useState({})
  const [generatingKey, setGeneratingKey] = useState(null)

  useEffect(() => {
    async function loadData() {
      try {
        const [cvsData, offersData, analysesData] = await Promise.all([
          apiGet('/cvs'),
          apiGet('/offers'),
          apiGet('/analyses'),
        ])
        setCvs(cvsData)
        setOffers(offersData)
        setAnalyses(analysesData)
        if (cvsData.length > 0) setCvId(String(cvsData[0].id))
        if (offersData.length > 0) setOfferId(String(offersData[0].id))
      } catch (err) {
        setError(err.message)
      }
    }
    loadData()
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    if (!cvId || !offerId) {
      setError('Necesitas al menos un CV y una oferta para analizar.')
      return
    }

    setLoading(true)
    try {
      const nuevo = await apiPost('/analyses', {
        cv_id: Number(cvId),
        offer_id: Number(offerId),
      })
      setAnalyses([nuevo, ...analyses])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleDelete(id) {
    setError('')
    try {
      await apiDelete(`/analyses/${id}`)
      setAnalyses((current) => current.filter((analysis) => analysis.id !== id))
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleGenerateDocument(analysisId, type) {
    setError('')
    const key = `${analysisId}-${type}`
    setGeneratingKey(key)
    try {
      const result = await apiPost(`/analyses/${analysisId}/document`, { type })
      setGeneratedDocs((current) => ({
        ...current,
        [analysisId]: {
          ...current[analysisId],
          [type]: result,
        },
      }))
    } catch (err) {
      setError(err.message)
    } finally {
      setGeneratingKey(null)
    }
  }

  async function handleCopy(text) {
    try {
      await navigator.clipboard.writeText(text)
    } catch {
      setError('No se pudo copiar el texto al portapapeles.')
    }
  }

  return (
    <main className="offers-page analyses-page">
      <h1>Mis análisis</h1>

      <form className="login-form analysis-form" onSubmit={handleSubmit}>
        <label>
          CV en PDF
          <select value={cvId} onChange={(e) => setCvId(e.target.value)}>
            <option value="">Selecciona un CV</option>
            {cvs.map((cv) => (
              <option key={cv.id} value={cv.id}>
                {cv.original_name}
              </option>
            ))}
          </select>
        </label>

        <label>
          Oferta de trabajo
          <select value={offerId} onChange={(e) => setOfferId(e.target.value)}>
            <option value="">Selecciona una oferta</option>
            {offers.map((offer) => (
              <option key={offer.id} value={offer.id}>
                {offer.title}
                {offer.company ? ` — ${offer.company}` : ''}
              </option>
            ))}
          </select>
        </label>

        {error && <p className="error">{error}</p>}

        <button type="submit" disabled={loading}>
          {loading ? 'Analizando...' : 'Analizar compatibilidad'}
        </button>
      </form>

      {analyses.length === 0 ? (
        <p>Todavía no tienes análisis guardados.</p>
      ) : (
        <ul className="offers-list">
          {analyses.map((analysis) => {
            const tips = analysis.recommendations
              ? analysis.recommendations.split('\n').filter(Boolean)
              : []

            return (
              <li key={analysis.id} className="analysis-card">
                <div className="analysis-header">
                  <div>
                    <strong>{analysis.offer?.title ?? 'Oferta'}</strong>
                    {analysis.offer?.company && <span> — {analysis.offer.company}</span>}
                    <p className="analysis-meta">CV: {analysis.cv?.original_name ?? 'PDF'}</p>
                  </div>
                  <span className="match-badge">{analysis.match_percentage ?? 0}%</span>
                </div>

                <div>
                  <p className="analysis-subtitle">Habilidades detectadas</p>
                  <div className="skills-row">
                    {(analysis.detected_skills ?? []).length > 0 ? (
                      analysis.detected_skills.map((skill) => (
                        <span key={skill} className="skill-tag skill-found">
                          {skill}
                        </span>
                      ))
                    ) : (
                      <span className="analysis-meta">Ninguna coincidencia detectada</span>
                    )}
                  </div>
                </div>

                <div>
                  <p className="analysis-subtitle">Habilidades faltantes</p>
                  <div className="skills-row">
                    {(analysis.missing_skills ?? []).length > 0 ? (
                      analysis.missing_skills.map((skill) => (
                        <span key={skill} className="skill-tag skill-missing">
                          {skill}
                        </span>
                      ))
                    ) : (
                      <span className="analysis-meta">Sin faltantes detectados</span>
                    )}
                  </div>
                </div>

                {tips.length > 0 && (
                  <div>
                    <p className="analysis-subtitle">Recomendaciones</p>
                    <ul className="tips-list">
                      {tips.map((tip, index) => (
                        <li key={index}>{tip}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="tracking-actions">
                  <button
                    type="button"
                    disabled={generatingKey === `${analysis.id}-summary`}
                    onClick={() => handleGenerateDocument(analysis.id, 'summary')}
                  >
                    {generatingKey === `${analysis.id}-summary`
                      ? 'Generando resumen...'
                      : 'Generar resumen'}
                  </button>
                  <button
                    type="button"
                    disabled={generatingKey === `${analysis.id}-cover_letter`}
                    onClick={() => handleGenerateDocument(analysis.id, 'cover_letter')}
                  >
                    {generatingKey === `${analysis.id}-cover_letter`
                      ? 'Generando carta...'
                      : 'Generar carta'}
                  </button>
                  <button
                    type="button"
                    className="btn-danger"
                    onClick={() => handleDelete(analysis.id)}
                  >
                    Eliminar análisis
                  </button>
                </div>

                {generatedDocs[analysis.id]?.summary && (
                  <div className="generated-doc">
                    <div className="analysis-header">
                      <p className="analysis-subtitle">Resumen profesional</p>
                      <button
                        type="button"
                        onClick={() => handleCopy(generatedDocs[analysis.id].summary.content)}
                      >
                        Copiar
                      </button>
                    </div>
                    <p className="generated-text">{generatedDocs[analysis.id].summary.content}</p>
                  </div>
                )}

                {generatedDocs[analysis.id]?.cover_letter && (
                  <div className="generated-doc">
                    <div className="analysis-header">
                      <p className="analysis-subtitle">Carta de presentación</p>
                      <button
                        type="button"
                        onClick={() => handleCopy(generatedDocs[analysis.id].cover_letter.content)}
                      >
                        Copiar
                      </button>
                    </div>
                    <p className="generated-text">
                      {generatedDocs[analysis.id].cover_letter.content}
                    </p>
                  </div>
                )}
              </li>
            )
          })}
        </ul>
      )}

      <Link to="/dashboard">Volver al panel</Link>
    </main>
  )
}

export default AnalysesPage

import { useEffect, useState } from 'react'
import Navbar from '../components/Navbar'
import { apiDelete, apiDownload, apiGet, apiPost } from '../api'

const SOURCE_LABELS = {
  openrouter: 'OpenRouter DeepSeek',
  local_llm: 'LLM local',
  rules: 'Reglas locales',
}

function getMatchTier(percentage) {
  if (percentage >= 75) return 'high'
  if (percentage >= 50) return 'medium'
  return 'low'
}

function AnalysesPage() {
  const [cvs, setCvs] = useState([])
  const [offers, setOffers] = useState([])
  const [analyses, setAnalyses] = useState([])
  const [cvId, setCvId] = useState('')
  const [offerId, setOfferId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [generatingKey, setGeneratingKey] = useState(null)
  const [copiedKey, setCopiedKey] = useState(null)
  const [comparing, setComparing] = useState(false)
  const [comparison, setComparison] = useState(null)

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
      const field =
        type === 'summary'
          ? 'summary_text'
          : type === 'interview_prep'
            ? 'interview_prep_text'
            : 'cover_letter_text'
      setAnalyses((current) =>
        current.map((analysis) =>
          analysis.id === analysisId ? { ...analysis, [field]: result.content } : analysis
        )
      )
    } catch (err) {
      setError(err.message)
    } finally {
      setGeneratingKey(null)
    }
  }

  async function handleCopy(text, key) {
    try {
      await navigator.clipboard.writeText(text)
      setCopiedKey(key)
      setTimeout(() => {
        setCopiedKey((current) => (current === key ? null : current))
      }, 2000)
    } catch {
      setError('No se pudo copiar el texto al portapapeles.')
    }
  }

  async function handleCompareCvs() {
    setError('')
    if (!offerId) {
      setError('Selecciona una oferta para comparar tus CVs.')
      return
    }
    setComparing(true)
    try {
      const data = await apiPost('/analyses/compare', { offer_id: Number(offerId) })
      setComparison(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setComparing(false)
    }
  }

  function handleDownload(text, filename) {
    const blob = new Blob([text], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  async function handleDownloadPdf(analysisId, type, filename) {
    setError('')
    try {
      await apiDownload(`/analyses/${analysisId}/document/${type}/pdf`, filename)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <Navbar />
      <main className="page-container">
        <div className="page-header">
          <h1>Mis análisis</h1>
          <p className="muted">Compara tu CV con una oferta y genera resumen o carta guardados.</p>
        </div>

        <form className="card form-stack" onSubmit={handleSubmit}>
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

          <div className="tracking-actions">
            <button type="submit" disabled={loading}>
              {loading ? 'Analizando...' : 'Analizar compatibilidad'}
            </button>
            <button
              type="button"
              className="btn-ghost"
              disabled={comparing || cvs.length === 0}
              onClick={handleCompareCvs}
            >
              {comparing ? 'Comparando...' : `Comparar mis CVs (${cvs.length})`}
            </button>
          </div>
        </form>

        {comparison && (
          <section className="card form-stack">
            <p className="analysis-subtitle">
              Ranking de CVs para {comparison.offer?.title}
            </p>
            <ul className="offers-list">
              {(comparison.ranking ?? []).map((item, idx) => {
                const tier = getMatchTier(item.match_percentage ?? 0)
                return (
                  <li key={item.cv_id} className="external-job-item">
                    <div className="analysis-header">
                      <div>
                        <strong>
                          #{idx + 1} {item.original_name}
                        </strong>
                        <p className="analysis-meta">
                          Coinciden: {(item.detected_skills ?? []).length} · Faltan:{' '}
                          {(item.missing_skills ?? []).length}
                        </p>
                      </div>
                      <span className={`match-badge match-${tier}`}>
                        {item.match_percentage ?? 0}%
                      </span>
                    </div>
                  </li>
                )
              })}
            </ul>
          </section>
        )}

        {analyses.length === 0 ? (
          <p className="muted">Todavía no tienes análisis guardados.</p>
        ) : (
          <ul className="offers-list">
            {analyses.map((analysis) => {
              const percentage = analysis.match_percentage ?? 0
              const tier = getMatchTier(percentage)
              const tips = analysis.recommendations
                ? analysis.recommendations.split('\n').filter(Boolean)
                : []
              const sourceLabel =
                SOURCE_LABELS[analysis.recommendation_source] ??
                (analysis.recommendation_source ? analysis.recommendation_source : null)
              const summaryKey = `${analysis.id}-summary-copy`
              const letterKey = `${analysis.id}-letter-copy`
              const interviewKey = `${analysis.id}-interview-copy`
              const safeTitle = (analysis.offer?.title ?? 'oferta')
                .toLowerCase()
                .replace(/[^a-z0-9]+/g, '-')
                .replace(/^-|-$/g, '')

              return (
                <li key={analysis.id} className="card analysis-card">
                  <div className="analysis-header">
                    <div>
                      <strong>{analysis.offer?.title ?? 'Oferta'}</strong>
                      {analysis.offer?.company && <span> — {analysis.offer.company}</span>}
                      <p className="analysis-meta">
                        CV: {analysis.cv?.original_name ?? 'PDF'}
                        {sourceLabel ? ` · Recomendaciones: ${sourceLabel}` : ''}
                      </p>
                    </div>
                    <span className={`match-badge match-${tier}`}>{percentage}%</span>
                  </div>

                  <div className="progress-track" aria-label={`Compatibilidad ${percentage}%`}>
                    <div
                      className={`progress-fill match-${tier}`}
                      style={{ width: `${Math.min(100, Math.max(0, percentage))}%` }}
                    />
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
                      disabled={generatingKey === `${analysis.id}-interview_prep`}
                      onClick={() => handleGenerateDocument(analysis.id, 'interview_prep')}
                    >
                      {generatingKey === `${analysis.id}-interview_prep`
                        ? 'Preparando...'
                        : 'Preparar entrevista'}
                    </button>
                    <button
                      type="button"
                      className="btn-danger"
                      onClick={() => handleDelete(analysis.id)}
                    >
                      Eliminar análisis
                    </button>
                  </div>

                  {analysis.summary_text && (
                    <div className="generated-doc">
                      <div className="analysis-header">
                        <p className="analysis-subtitle">Resumen profesional</p>
                        <div className="tracking-actions">
                          <button
                            type="button"
                            onClick={() => handleCopy(analysis.summary_text, summaryKey)}
                          >
                            {copiedKey === summaryKey ? '¡Copiado!' : 'Copiar'}
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              handleDownload(
                                analysis.summary_text,
                                `resumen-${safeTitle || analysis.id}.txt`
                              )
                            }
                          >
                            Descargar .txt
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              handleDownloadPdf(
                                analysis.id,
                                'summary',
                                `resumen-${safeTitle || analysis.id}.pdf`
                              )
                            }
                          >
                            Descargar PDF
                          </button>
                        </div>
                      </div>
                      <p className="generated-text">{analysis.summary_text}</p>
                    </div>
                  )}

                  {analysis.cover_letter_text && (
                    <div className="generated-doc">
                      <div className="analysis-header">
                        <p className="analysis-subtitle">Carta de presentación</p>
                        <div className="tracking-actions">
                          <button
                            type="button"
                            onClick={() => handleCopy(analysis.cover_letter_text, letterKey)}
                          >
                            {copiedKey === letterKey ? '¡Copiado!' : 'Copiar'}
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              handleDownload(
                                analysis.cover_letter_text,
                                `carta-${safeTitle || analysis.id}.txt`
                              )
                            }
                          >
                            Descargar .txt
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              handleDownloadPdf(
                                analysis.id,
                                'cover_letter',
                                `carta-${safeTitle || analysis.id}.pdf`
                              )
                            }
                          >
                            Descargar PDF
                          </button>
                        </div>
                      </div>
                      <p className="generated-text">{analysis.cover_letter_text}</p>
                    </div>
                  )}

                  {analysis.interview_prep_text && (
                    <div className="generated-doc">
                      <div className="analysis-header">
                        <p className="analysis-subtitle">Preguntas de entrevista</p>
                        <div className="tracking-actions">
                          <button
                            type="button"
                            onClick={() => handleCopy(analysis.interview_prep_text, interviewKey)}
                          >
                            {copiedKey === interviewKey ? '¡Copiado!' : 'Copiar'}
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              handleDownload(
                                analysis.interview_prep_text,
                                `entrevista-${safeTitle || analysis.id}.txt`
                              )
                            }
                          >
                            Descargar .txt
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              handleDownloadPdf(
                                analysis.id,
                                'interview_prep',
                                `entrevista-${safeTitle || analysis.id}.pdf`
                              )
                            }
                          >
                            Descargar PDF
                          </button>
                        </div>
                      </div>
                      <p className="generated-text">{analysis.interview_prep_text}</p>
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        )}
      </main>
    </>
  )
}

export default AnalysesPage

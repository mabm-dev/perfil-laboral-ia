import { useEffect, useState } from 'react'
import Navbar from '../components/Navbar'
import { apiDelete, apiGet, apiUpload } from '../api'

function CvsPage() {
  const [cvs, setCvs] = useState([])
  const [file, setFile] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    async function loadCvs() {
      try {
        setCvs(await apiGet('/cvs'))
      } catch (err) {
        setError(err.message)
      }
    }
    loadCvs()
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    if (!file) {
      setError('Selecciona un archivo PDF')
      return
    }

    const formData = new FormData()
    formData.append('file', file)

    try {
      const nuevo = await apiUpload('/cvs', formData)
      setCvs([nuevo, ...cvs])
      setFile(null)
      event.target.reset()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleDelete(id) {
    setError('')
    try {
      await apiDelete(`/cvs/${id}`)
      setCvs((current) => current.filter((cv) => cv.id !== id))
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <Navbar />
      <main className="page-container">
        <div className="page-header">
          <h1>Mis CVs</h1>
          <p className="muted">Sube tus currículums en PDF (máx. 5 MB) para analizarlos.</p>
        </div>

        <form className="card form-stack" onSubmit={handleSubmit}>
          <label>
            CV en PDF
            <input
              type="file"
              accept="application/pdf"
              onChange={(e) => setFile(e.target.files[0])}
            />
          </label>
          {error && <p className="error">{error}</p>}
          <button type="submit">Subir CV</button>
        </form>

        <ul className="offers-list">
          {cvs.map((cv) => (
            <li key={cv.id} className="card analysis-header">
              <span>{cv.original_name}</span>
              <button
                type="button"
                className="btn-danger"
                onClick={() => handleDelete(cv.id)}
              >
                Eliminar
              </button>
            </li>
          ))}
        </ul>
      </main>
    </>
  )
}

export default CvsPage

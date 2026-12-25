import { NavLink, useNavigate } from 'react-router-dom'

function Navbar() {
  const navigate = useNavigate()

  function handleLogout() {
    localStorage.removeItem('token')
    navigate('/')
  }

  return (
    <header className="top-nav">
      <div className="top-nav-inner">
        <span className="brand">PerfilLaboralIA</span>
        <nav className="top-nav-links">
          <NavLink to="/dashboard">Panel</NavLink>
          <NavLink to="/ofertas">Ofertas</NavLink>
          <NavLink to="/cvs">CVs</NavLink>
          <NavLink to="/analisis">Análisis</NavLink>
        </nav>
        <button type="button" className="btn-ghost" onClick={handleLogout}>
          Salir
        </button>
      </div>
    </header>
  )
}

export default Navbar

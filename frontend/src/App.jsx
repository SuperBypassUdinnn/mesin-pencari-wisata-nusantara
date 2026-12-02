import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import { Compass } from 'lucide-react'
import SearchPage from './pages/SearchPage.jsx'
import DashboardPage from './pages/DashboardPage.jsx'

function Header() {
  return (
    <header className="site-header">
      <div className="site-header-inner">
        <NavLink className="brand" to="/" aria-label="WisataNusantara, beranda">
          <Compass size={23} strokeWidth={2} aria-hidden="true" />
          <span>WisataNusantara</span>
        </NavLink>
        <nav className="site-nav" aria-label="Navigasi utama">
          <NavLink to="/" end className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>Search</NavLink>
          <NavLink to="/evaluation" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>Evaluation</NavLink>
        </nav>
      </div>
    </header>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <Header />
        <main className="main-container">
          <Routes>
            <Route path="/" element={<SearchPage />} />
            <Route path="/evaluation" element={<DashboardPage />} />
            <Route path="*" element={<div className="panel empty-state"><h1>Halaman tidak ditemukan</h1><NavLink to="/" className="text-link">Kembali ke Search</NavLink></div>} />
          </Routes>
        </main>
        <footer className="site-footer">Kelompok 10 · Praktikum Penelusuran Informasi · Universitas Syiah Kuala</footer>
      </div>
    </BrowserRouter>
  )
}
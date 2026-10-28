export default function HomePage() {
  return (
    <div className="space-y-8">
      {/* Page topbar */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <span className="text-slate-400 text-sm font-medium uppercase tracking-wide">Catálogo</span>
          <h1 className="font-playfair font-black text-2xl text-white tracking-tight">Películas</h1>
        </div>
        <div className="flex items-center gap-4">
          <div className="relative group">
            <button className="flex items-center gap-2 px-3 py-2 rounded-lg border border-white/7 bg-[#111111] hover:bg-[#141414] hover:border-amber-500/50 transition-all">
              <img src="/static/images/default.avif" alt="Perfil" className="w-8 h-8 rounded-full object-cover border border-white/7" />
              <span className="hidden sm:block text-sm font-medium text-white">Administrador del Sistema</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="text-slate-400">
                <path d="M6 9l6 6 6-6" />
              </svg>
            </button>
            <div className="absolute right-0 mt-2 w-56 bg-[#111111] border border-white/7 rounded-lg shadow-xl shadow-black/60 hidden group-hover:block z-50">
              <div className="px-4 py-3 border-b border-white/7">
                <div className="flex flex-col gap-1">
                  <strong className="text-white text-sm">Administrador del Sistema</strong>
                  <span className="text-slate-500 text-xs">admin@cine.local</span>
                </div>
              </div>
              <div className="border-y border-white/7">
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><circle cx="12" cy="8" r="4" /><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" /></svg>
                  Mi Perfil
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><circle cx="12" cy="12" r="3" /><path d="M19.07 4.93a10 10 0 0 1 0 14.14M4.93 4.93a10 10 0 0 0 0 14.14" /></svg>
                  Configuración
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M9 11l3 3L22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" /></svg>
                  Mi Watchlist
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M12 5v14M5 12h14" /></svg>
                  Proponer película / serie
                </button>
                <div className="border-t border-white/7"></div>
                <a href="/logout" className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><polyline points="16 17 21 12 16 7" /><line x1="21" y1="12" x2="9" y2="12" /></svg>
                  Cerrar Sesión
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Carruseles de categorías */}
      <div className="grid grid-cols-1 gap-8">
        <div className="category-section">
          <div className="category-header mb-4">
            <h3 className="font-playfair font-black text-xl text-amber-400">Novedades</h3>
          </div>
          <div className="carousel-container relative">
            <button className="carousel-btn prev absolute left-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white/7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all">
              <span>&lsaquo;</span>
            </button>
            <div className="carousel-track flex gap-4 overflow-x-auto pb-4 scrollbar-hide" id="carousel-Novedades">
              <div className="carousel-item flex-shrink-0 min-w-[200px]">
                <div className="card-gradient-wrapper">
                  <div className="media-card new-movie">
                    <img className="movie-thumb loaded" alt="Rage of Stars" loading="lazy" src="https://via.placeholder.com/200x300?text=Rage+of+Stars" data-movie-title="Rage of Stars" data-movie-year="2026" data-poster-id="832" />
                    <div className="movie-title">Rage of Stars</div>
                    <span className="new-badge hoy">HOY</span>
                    <span className="lang-badge lang-en">Inglés</span>
                  </div>
                </div>
              </div>
              <div className="carousel-item flex-shrink-0 min-w-[200px]">
                <div className="card-gradient-wrapper">
                  <div className="media-card new-movie">
                    <img className="movie-thumb loaded" alt="Colony" loading="lazy" src="https://via.placeholder.com/200x300?text=Colony" data-movie-title="Colony" data-movie-year="2026" data-poster-id="831" />
                    <div className="movie-title">Colony</div>
                    <span className="new-badge ayer">AYER</span>
                    <span className="lang-badge lang-en">Inglés</span>
                  </div>
                </div>
              </div>
              <div className="carousel-item flex-shrink-0 min-w-[200px]">
                <div className="card-gradient-wrapper">
                  <div className="media-card new-movie">
                    <img className="movie-thumb loaded" alt="Hostel" loading="lazy" src="https://via.placeholder.com/200x300?text=Hostel" data-movie-title="Hostel" data-movie-year="2005" data-poster-id="830" />
                    <div className="movie-title">Hostel</div>
                    <span className="new-badge semana">HACE 2 DÍAS</span>
                    <span className="lang-badge lang-en">Inglés</span>
                  </div>
                </div>
              </div>
            </div>
            <button className="carousel-btn next absolute right-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white/7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all">
              <span>&rsaquo;</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

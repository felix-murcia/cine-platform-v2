"use client"

import { useState, useEffect } from "react"
import { RefreshCw, Tv, Download, Sparkles, User, UserPlus, Edit2 } from "lucide-react"
import { apiClient } from "@/lib/api"
import styles from './page.module.css'

const statCards = [
  { title: "Películas", subtitle: "En catálogo", value: 142, icon: "🎬" },
  { title: "Series", subtitle: "En catálogo", value: 38, icon: "📺" },
  { title: "Usuarios", subtitle: "Registrados", value: 1210, icon: "👥" },
  { title: "Jobs activos", subtitle: "Optimizando", value: 0, icon: "⚡" },
  { title: "Downloads", subtitle: "Activos", value: 3, icon: "⬇️" },
]

const services = [
  "Transmission",
  "Base de Datos",
  "Disco",
  "Prowlarr",
  "Jackett",
  "FFmpeg API",
]

interface UserType {
  id: string
  email: string
  username: string
  role: string
  is_active: boolean
  created_at?: string | null
}

interface UsersPage {
  items: UserType[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export default function AdminPage() {
  const [refreshing, setRefreshing] = useState(false)
  const [users, setUsers] = useState<UserType[]>([])
  const [usersLoading, setUsersLoading] = useState(true)
  const [usersError, setUsersError] = useState<string | null>(null)

  const fetchUsers = async () => {
    try {
      setUsersLoading(true)
      setUsersError(null)
      const data = await apiClient.get<UsersPage>('/users?limit=20&offset=0')
      setUsers(data.items ?? [])
    } catch (err: any) {
      setUsersError(err?.response?.data?.detail || "Error al cargar usuarios")
    } finally {
      setUsersLoading(false)
    }
  }

  const handleRefresh = async () => {
    setRefreshing(true)
    await fetchUsers()
    setRefreshing(false)
  }

  useEffect(() => {
    fetchUsers()
  }, [])

  return (
    <div className={styles.page}>
      {/* Page topbar */}
      <header className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Panel Admin</span>
          <h1 className={styles.pageHeading}>Panel de Administración</h1>
        </div>
        <div className={styles.pageTopbarRight}>
          <button
            className={styles.refreshBtn}
            onClick={handleRefresh}
            disabled={refreshing}
          >
            <RefreshCw size={16} className={refreshing ? "animate-spin" : ""} />
            {refreshing ? "Actualizando..." : "Actualizar"}
          </button>
        </div>
      </header>

      {/* Stats Grid */}
      <div className={styles.statsGrid}>
        {statCards.map(s => (
          <article key={s.title} className={styles.statCard}>
            <div className={styles.statIcon} aria-hidden="true">
              <span style={{ fontSize: "1.5rem" }}>{s.icon}</span>
            </div>
            <p className={styles.statValue}>{s.value}</p>
            <p className={styles.statTitle}>{s.title}</p>
            <p className={styles.statSubtitle}>{s.subtitle}</p>
          </article>
        ))}
      </div>

      {/* Estado de Servicios */}
      <section className={styles.section}>
        <header className={styles.sectionHeader}>
          <h2 className={styles.sectionTitle}>
            <span className={styles.sectionTitleIcon} aria-hidden="true">
              <Download size={20} />
            </span>
            Estado de Servicios
          </h2>
        </header>
        <div className={styles.sectionContent}>
          <div className={styles.servicesGrid}>
            {services.map(s => (
              <div key={s} className={styles.serviceCard}>
                <span className={styles.serviceName}>{s}</span>
                <div className={styles.serviceStatus}>
                  <span className={`${styles.serviceDot} ${styles.statusDotActive}`} aria-hidden="true" />
                  <span>Activo</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Optimizaciones */}
      <section className={styles.section}>
        <header className={styles.sectionHeader}>
          <h2 className={styles.sectionTitle}>
            <span className={styles.sectionTitleIcon} aria-hidden="true">
              <Sparkles size={20} />
            </span>
            Optimizaciones
          </h2>
        </header>
        <div className={styles.sectionContent}>
          <p className={styles.optimizationsEmpty}>Sin jobs activos.</p>
        </div>
      </section>

      {/* Usuarios */}
      <section className={`${styles.section} ${styles.usersSection}`}>
        <header className={styles.usersHeader}>
          <h2 className={styles.usersHeaderTitle}>
            <span className={styles.usersHeaderTitleIcon} aria-hidden="true">
              <User size={20} />
            </span>
            Usuarios
          </h2>
          <button className={styles.createUserBtn} onClick={() => alert("Crear usuario - pendiente")}>
            <UserPlus size={16} /> Nuevo usuario
          </button>
        </header>

        <div className={styles.usersTableWrapper}>
          {usersLoading && (
            <div className={styles.loadingState}>
              <RefreshCw className="animate-spin" size={24} style={{ color: "var(--accent-color)" }} />
              <p>Cargando usuarios...</p>
            </div>
          )}

          {usersError && (
            <div className={styles.errorState}>
              <p>{usersError}</p>
              <button className={styles.refreshBtn} onClick={fetchUsers}>
                <RefreshCw size={16} /> Reintentar
              </button>
            </div>
          )}

          {!usersLoading && !usersError && (
            <table className={styles.usersTable} role="grid">
              <thead>
                <tr>
                  <th scope="col">ID</th>
                  <th scope="col">Usuario</th>
                  <th scope="col">Email</th>
                  <th scope="col">Rol</th>
                  <th scope="col">Estado</th>
                  <th scope="col">Registrado</th>
                  <th scope="col">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {users.length === 0 ? (
                  <tr>
                    <td colSpan={7} style={{ textAlign: "center", padding: "48px", color: "var(--text-secondary)" }}>
                      Sin usuarios registrados.
                    </td>
                  </tr>
                ) : (
                  users.map(u => (
                    <tr key={u.id}>
                      <td style={{ fontFamily: "monospace", fontSize: "0.75rem", color: "var(--text-secondary)" }}>
                        {u.id.slice(0, 8)}…
                      </td>
                      <td>{u.username}</td>
                      <td style={{ wordBreak: "break-all", maxWidth: "200px" }}>{u.email}</td>
                      <td>
                        <span className={`${styles.roleBadge} ${u.role === "admin" ? styles.roleBadgeAdmin : styles.roleBadgeUser}`}>
                          {u.role}
                        </span>
                      </td>
                      <td>
                        <span className={`${styles.statusBadge} ${u.is_active ? styles.statusBadgeActive : styles.statusBadgeInactive}`}>
                          <span className={`${styles.statusDot} ${u.is_active ? styles.statusDotActive : styles.statusDotInactive}`} aria-hidden="true" />
                          {u.is_active ? "Activo" : "Inactivo"}
                        </span>
                      </td>
                      <td style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                        {u.created_at ? new Date(u.created_at).toLocaleDateString("es-ES") : "—"}
                      </td>
                      <td>
                        <button
                          className={styles.editBtn}
                          onClick={() => alert(`Editar usuario ${u.username} - pendiente`)}
                          title="Editar"
                          aria-label={`Editar ${u.username}`}
                        >
                          <Edit2 size={14} />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          )}
        </div>
      </section>
    </div>
  )
}
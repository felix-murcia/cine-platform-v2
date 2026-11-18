"use client"

import Link from "next/link"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import {
  Film,
  Tv,
  Users,
  RefreshCw,
  UserPlus,
  Edit2,
} from "lucide-react"
import { apiClient } from "@/lib/api"
import CineLogo from "@/components/CineLogo"
import styles from './page.module.css'

interface PageResponse {
  items: unknown[]
  total: number
}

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

function useAdminStats() {
  const movies = useQuery({
    queryKey: ['admin', 'stats', 'movies'],
    queryFn: () => apiClient.get<PageResponse>('/catalog/movies?limit=1&offset=0'),
  })

  const series = useQuery({
    queryKey: ['admin', 'stats', 'series'],
    queryFn: () => apiClient.get<PageResponse>('/catalog/series?limit=1&offset=0'),
  })

  const users = useQuery({
    queryKey: ['admin', 'users'],
    queryFn: () => apiClient.get<UsersPage>('/users?limit=20&offset=0'),
  })

  return { movies, series, users }
}

export default function AdminPage() {
  const queryClient = useQueryClient()
  const { movies, series, users } = useAdminStats()

  const isRefreshing =
    movies.isFetching || series.isFetching || users.isFetching

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['admin', 'stats'] })
    queryClient.invalidateQueries({ queryKey: ['admin', 'users'] })
  }

  const stats = [
    {
      title: 'Películas',
      subtitle: 'En catálogo',
      value: movies.data?.total,
      isLoading: movies.isLoading,
      icon: Film,
    },
    {
      title: 'Series',
      subtitle: 'En catálogo',
      value: series.data?.total,
      isLoading: series.isLoading,
      icon: Tv,
    },
    {
      title: 'Usuarios',
      subtitle: 'Registrados',
      value: users.data?.total,
      isLoading: users.isLoading,
      icon: Users,
    },
  ]

  const usersLoading = users.isLoading
  const usersError = users.isError
    ? 'Error al cargar usuarios'
    : null
  const userList = users.data?.items ?? []

  return (
    <div className={styles.page}>
      <header className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <div className={styles.adminLogo}>
            <CineLogo size={36} />
          </div>
          <span className={styles.pageLabel}>Panel Admin</span>
          <h1 className={styles.pageHeading}>Panel de Administración</h1>
        </div>
        <div className={styles.pageTopbarRight}>
          <button
            className={styles.refreshBtn}
            onClick={refresh}
            disabled={isRefreshing}
          >
            <RefreshCw size={16} className={isRefreshing ? "animate-spin" : ""} />
            {isRefreshing ? "Actualizando..." : "Actualizar"}
          </button>
        </div>
      </header>

      <div className={styles.statsGrid}>
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <article key={stat.title} className={styles.statCard}>
              <div className={styles.statIcon} aria-hidden="true">
                <Icon size={22} />
              </div>
              <p className={styles.statValue}>
                {stat.isLoading ? '—' : (stat.value ?? '—')}
              </p>
              <p className={styles.statTitle}>{stat.title}</p>
              <p className={styles.statSubtitle}>{stat.subtitle}</p>
            </article>
          )
        })}
      </div>

      <section className={`${styles.section} ${styles.usersSection}`}>
        <header className={styles.usersHeader}>
          <h2 className={styles.usersHeaderTitle}>
            <span className={styles.usersHeaderTitleIcon} aria-hidden="true">
              <Users size={20} />
            </span>
            Usuarios
          </h2>
          <Link href="/admin/manage" className={styles.createUserBtn}>
            <UserPlus size={16} /> Nuevo usuario
          </Link>
        </header>

        <div className={styles.usersTableWrapper}>
          {usersLoading && (
            <div className={styles.loadingState}>
              <RefreshCw className="animate-spin" size={24} />
              <p>Cargando usuarios...</p>
            </div>
          )}

          {usersError && (
            <div className={styles.errorState}>
              <p>{usersError}</p>
              <button className={styles.refreshBtn} onClick={refresh}>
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
                {userList.length === 0 ? (
                  <tr>
                    <td colSpan={7} className={styles.emptyState}>
                      Sin usuarios registrados.
                    </td>
                  </tr>
                ) : (
                  userList.map((user) => (
                    <tr key={user.id}>
                      <td className={styles.monoCell}>{user.id.slice(0, 8)}…</td>
                      <td>{user.username}</td>
                      <td className={styles.emailCell}>{user.email}</td>
                      <td>
                        <span className={`${styles.roleBadge} ${user.role === "admin" ? styles.roleBadgeAdmin : styles.roleBadgeUser}`}>
                          {user.role}
                        </span>
                      </td>
                      <td>
                        <span className={`${styles.statusBadge} ${user.is_active ? styles.statusBadgeActive : styles.statusBadgeInactive}`}>
                          <span className={`${styles.statusDot} ${user.is_active ? styles.statusDotActive : styles.statusDotInactive}`} aria-hidden="true" />
                          {user.is_active ? "Activo" : "Inactivo"}
                        </span>
                      </td>
                      <td className={styles.dateCell}>
                        {user.created_at ? new Date(user.created_at).toLocaleDateString("es-ES") : "—"}
                      </td>
                      <td>
                        <Link
                          href="/admin/manage"
                          className={styles.editBtn}
                          title="Editar"
                          aria-label={`Editar ${user.username}`}
                        >
                          <Edit2 size={14} />
                        </Link>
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

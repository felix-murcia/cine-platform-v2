"use client";

import { useState, useEffect } from "react";
import {
  Film,
  Tv,
  Users,
  Sparkles,
  Download,
  UserPlus,
  Edit2,
  Trash2,
  Save,
  X,
  RefreshCw,
  Database,
  HardDrive,
  Server,
  Cpu,
} from "lucide-react";
import { useAuthStore } from "@/stores/authStore";
import {
  useUsers,
  useCreateUser,
  useUpdateUser,
} from "@/components/useUsers";
import styles from "./page.module.css";

interface UserFormData {
  email: string;
  username: string;
  role: string;
  is_active: boolean;
}

interface StatCardData {
  title: string;
  subtitle: string;
  value: number | string;
  icon: React.ElementType;
  storagePercent?: number;
  storageStatus?: "ok" | "warn" | "danger";
}

interface ServiceCardData {
  id: string;
  name: string;
  icon: React.ElementType;
  status: "ok" | "error" | "loading";
  details: string;
}

interface JobData {
  id: string;
  name: string;
  status: "running" | "pending" | "completed" | "failed" | "cancelled";
  progress: number;
  meta: string;
}

export default function AdminManagePage() {
  const { user } = useAuthStore();
  const displayName = user?.username || user?.email || "Usuario";
  const userEmail = user?.email || "";

  const { data: usersPage, isLoading: usersLoading, error: usersError, refetch: refetchUsers } = useUsers(50, 0);
  const users = usersPage?.items ?? [];

  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showEditDialog, setShowEditDialog] = useState(false);
  const [editingUserId, setEditingUserId] = useState<string | null>(null);
  const [formData, setFormData] = useState<UserFormData>({
    email: "",
    username: "",
    role: "user",
    is_active: true,
  });

  const [activeOptimTab, setActiveOptimTab] = useState<"active" | "history">("active");
  const [services, setServices] = useState<ServiceCardData[]>([
    { id: "transmission", name: "Transmission", icon: Server, status: "loading", details: "Comprobando..." },
    { id: "database", name: "Base de Datos", icon: Database, status: "loading", details: "Comprobando..." },
    { id: "disk", name: "Disco", icon: HardDrive, status: "loading", details: "Comprobando..." },
    { id: "prowlarr", name: "Prowlarr", icon: Cpu, status: "loading", details: "Comprobando..." },
    { id: "jackett", name: "Jackett", icon: Cpu, status: "loading", details: "Comprobando..." },
    { id: "ffmpeg", name: "FFmpeg API", icon: Cpu, status: "loading", details: "Comprobando..." },
  ]);

  const [jobs, setJobs] = useState<JobData[]>([]);
  const [historyJobs, setHistoryJobs] = useState<JobData[]>([]);
  const [stats, setStats] = useState<StatCardData[]>([
    { title: "Películas", subtitle: "En catálogo", value: "—", icon: Film },
    { title: "Series", subtitle: "En catálogo", value: "—", icon: Tv },
    { title: "Usuarios", subtitle: "Registrados", value: "—", icon: Users },
    { title: "Almacenamiento", subtitle: "Uso de disco", value: "—", icon: HardDrive, storagePercent: 0, storageStatus: "ok" },
    { title: "Optimizaciones", subtitle: "Completadas", value: "—", icon: Sparkles },
    { title: "Ratio compresión", subtitle: "Promedio", value: "—", icon: Download },
  ]);

  const [refreshing, setRefreshing] = useState(false);

  const createUser = useCreateUser();
  const updateUser = useUpdateUser();

  const openCreateDialog = () => {
    setFormData({ email: "", username: "", role: "user", is_active: true });
    setEditingUserId(null);
    setShowCreateDialog(true);
  };

  const openEditDialog = (u: UserType) => {
    setFormData({
      email: u.email,
      username: u.username,
      role: u.role,
      is_active: u.is_active,
    });
    setEditingUserId(u.id);
    setShowEditDialog(true);
  };

  const handleCreate = async () => {
    try {
      await createUser.mutateAsync({
        email: formData.email,
        username: formData.username,
        role: formData.role,
        is_active: formData.is_active,
      });
      setShowCreateDialog(false);
      refetchUsers();
    } catch (error) {
      console.error("Error creando usuario:", error);
    }
  };

  const handleUpdate = async () => {
    if (!editingUserId) return;
    try {
      await updateUser.mutateAsync({
        userId: editingUserId,
        data: {
          email: formData.email,
          username: formData.username,
          role: formData.role,
          is_active: formData.is_active,
        },
      });
      setShowEditDialog(false);
      setEditingUserId(null);
      refetchUsers();
    } catch (error) {
      console.error("Error actualizando usuario:", error);
    }
  };

  const refreshAll = async () => {
    setRefreshing(true);
    try {
      const res = await fetch("/api/admin/stats");
      if (res.ok) {
        const data = await res.json();
        if (data.success) {
          setStats((prev) =>
            prev.map((s) => {
              if (s.title === "Películas") return { ...s, value: data.movies };
              if (s.title === "Series") return { ...s, value: data.series };
              if (s.title === "Usuarios") return { ...s, value: data.users };
              if (s.title === "Almacenamiento") return { ...s, value: data.storage_used, storagePercent: data.storage_percent, storageStatus: data.storage_status };
              if (s.title === "Optimizaciones") return { ...s, value: data.optimizations };
              if (s.title === "Ratio compresión") return { ...s, value: data.compression_ratio };
              return s;
            })
          );
        }
      }
    } catch {
      console.error("Error fetching stats");
    }

    try {
      const res = await fetch("/api/admin/services");
      if (res.ok) {
        const data = await res.json();
        if (data.success) {
          setServices(data.services);
        }
      }
    } catch {
      console.error("Error fetching services");
    }

    try {
      const res = await fetch("/api/admin/jobs?active=true");
      if (res.ok) {
        const data = await res.json();
        if (data.success) setJobs(data.jobs);
      }
    } catch {
      console.error("Error fetching active jobs");
    }

    try {
      const res = await fetch("/api/admin/jobs?history=true");
      if (res.ok) {
        const data = await res.json();
        if (data.success) setHistoryJobs(data.jobs);
      }
    } catch {
      console.error("Error fetching job history");
    }

    refetchUsers();
    setRefreshing(false);
  };

  useEffect(() => {
    refreshAll();
  }, []);

  return (
    <div className={styles.adminContainer}>
      {/* Header */}
      <div className={styles.adminHeader}>
        <div className={styles.adminHeaderTitle}>
          <h1>
            <RefreshCw width={20} height={20} strokeWidth={1.5} />
            Panel de Administración
          </h1>
          <p>{userEmail || displayName}</p>
        </div>
        <button
          className={`${styles.refreshBtn} ${refreshing ? styles.spinning : ""}`}
          onClick={refreshAll}
          disabled={refreshing}
          title="Actualizar datos"
        >
          <RefreshCw
            width={15}
            height={15}
            strokeWidth={2}
          />
          Actualizar
        </button>
      </div>

      {/* Estadísticas */}
      <div className={styles.adminSection}>
        <h2>
          <svg width={14} height={14} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
            <line x1="18" y1="20" x2="18" y2="10" /><line x1="12" y1="20" x2="12" y2="4" /><line x1="6" y1="20" x2="6" y2="14" />
          </svg>
          Estadísticas del Sistema
        </h2>
        <div className={styles.adminStats} id="stats-grid">
          {stats.map((s, i) => (
            <div key={s.title} className={styles.statCard} data-stat={s.title.toLowerCase()}>
              <div className={styles.statIcon}>
                <s.icon width={18} height={18} strokeWidth={1.5} />
              </div>
              <h3 id={`stat-${s.title.toLowerCase()}`}>{s.value}</h3>
              <p>{s.title}</p>
              {s.storagePercent !== undefined && (
                <div className={styles.storageBarWrap}>
                  <div
                    className={`${styles.storageBar} ${s.storageStatus === "warn" ? styles.warn : s.storageStatus === "danger" ? styles.danger : ""}`}
                    id="storage-bar"
                    style={{ width: `${s.storagePercent}%` }}
                  ></div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Servicios */}
      <div className={styles.adminSection}>
        <h2>
          <svg width={14} height={14} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
            <path d="M22 12h-4l-3 9L9 3l-3 9H2" />
          </svg>
          Estado de Servicios
        </h2>
        <div className={styles.servicesGrid} id="services-grid">
          {services.map((svc) => (
            <div key={svc.id} className={`${styles.serviceCard} ${svc.status === "ok" ? styles.ok : svc.status === "error" ? styles.error : ""}`} id={`svc-${svc.id}`}>
              <div className={styles.serviceHeader}>
                <span className={styles.serviceDot}></span>
                <strong>{svc.name}</strong>
              </div>
              <div className={styles.serviceDetails} id={`svc-${svc.id}-details`}>{svc.details}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Optimizaciones */}
      <div className={styles.adminSection}>
        <h2>
          <svg width={14} height={14} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
            <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
          </svg>
          Optimizaciones
        </h2>

        <div className={styles.tabs}>
          <button
            className={`${styles.tabBtn} ${activeOptimTab === "active" ? styles.active : ""}`}
            onClick={() => setActiveOptimTab("active")}
          >
            Activos
          </button>
          <button
            className={`${styles.tabBtn} ${activeOptimTab === "history" ? styles.active : ""}`}
            onClick={() => setActiveOptimTab("history")}
          >
            Historial
          </button>
        </div>

        {activeOptimTab === "active" ? (
          <div id="tab-active">
            {jobs.length > 0 ? (
              <div className={styles.jobsList}>
                {jobs.map((job) => (
                  <div key={job.id} className={styles.jobCard}>
                    <div className={styles.jobCardHeader}>
                      <span className={styles.jobName}>{job.name}</span>
                      <span className={`${styles.jobBadge} ${styles[job.status]}`}>{job.status}</span>
                    </div>
                    <div className={styles.progressWrap}>
                      <div className={styles.progressFill} style={{ width: `${job.progress}%` }}></div>
                    </div>
                    <div className={styles.jobMeta}>{job.meta}</div>
                  </div>
                ))}
              </div>
            ) : (
              <div className={styles.emptyState}>Sin jobs activos.</div>
            )}
          </div>
        ) : (
          <div id="tab-history">
            {historyJobs.length > 0 ? (
              <div className={styles.tableWrap}>
                <table className={styles.dataTable} id="history-table">
                  <thead>
                    <tr>
                      <th>Nombre</th>
                      <th>Categoría</th>
                      <th>Estado</th>
                      <th>Tamaño inicial</th>
                      <th>Compresión</th>
                      <th>Tamaño final</th>
                      <th>Fecha</th>
                    </tr>
                  </thead>
                  <tbody id="history-tbody">
                    {historyJobs.map((job) => (
                      <tr key={job.id}>
                        <td>{job.name}</td>
                        <td>{job.meta.split("·")[0]?.trim() || "—"}</td>
                        <td><span className={`${styles.jobBadge} ${styles[job.status]}`}>{job.status}</span></td>
                        <td>—</td>
                        <td>—</td>
                        <td>—</td>
                        <td>{job.meta.split("·")[1]?.trim() || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className={styles.emptyState}>Sin historial de optimizaciones.</div>
            )}
          </div>
        )}
      </div>

      {/* Usuarios */}
      <div className={styles.adminSection}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px", flexWrap: "wrap", gap: "16px" }}>
          <h2>
            <Users width={14} height={14} strokeWidth={2} />
            Usuarios
          </h2>
          <button
            onClick={openCreateDialog}
            className={`${styles.dialogBtn} ${styles.primary}`}
            style={{ padding: "8px 16px", fontSize: "12px" }}
          >
            <UserPlus width={14} height={14} />
            Nuevo usuario
          </button>
        </div>

        {usersLoading && (
          <div style={{ textAlign: "center", padding: "48px", color: "var(--a-text-2)" }}>
            Cargando usuarios...
          </div>
        )}

        {usersError && (
          <div style={{ textAlign: "center", padding: "48px", color: "var(--a-error)" }}>
            Error cargando usuarios
          </div>
        )}

        {!usersLoading && !usersError && (
          <div className={styles.tableWrap}>
            <table className={styles.dataTable} id="users-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Usuario</th>
                  <th>Email</th>
                  <th>Rol</th>
                  <th>Estado</th>
                  <th>Registrado</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody id="users-tbody">
                {users.length === 0 ? (
                  <tr>
                    <td colSpan={7} className={styles.emptyState} style={{ border: "none" }}>
                      Sin usuarios registrados.
                    </td>
                  </tr>
                ) : (
                  users.map((u) => (
                    <tr key={u.id}>
                      <td style={{ fontFamily: "monospace", fontSize: "12px", color: "var(--a-text-3)" }}>{u.id}</td>
                      <td>{u.username}</td>
                      <td>{u.email}</td>
                      <td>
                        <span className={`${styles.roleBadge} ${u.role === "admin" ? styles.admin : styles.user}`}>
                          {u.role}
                        </span>
                      </td>
                      <td>
                        <span className={`${styles.activeBadge} ${u.is_active ? styles.active : styles.inactive}`}>
                          {u.is_active ? "Activo" : "Inactivo"}
                        </span>
                      </td>
                      <td style={{ fontSize: "12px", color: "var(--a-text-2)" }}>
                        {u.created_at ? new Date(u.created_at).toLocaleDateString("es-ES") : "—"}
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <button
                          onClick={() => openEditDialog(u)}
                          className={`${styles.actionBtn}`}
                          title="Editar"
                        >
                          <Edit2 width={14} height={14} />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* Diálogo: Crear usuario */}
        {showCreateDialog && (
          <div className={styles.dialogOverlay} onClick={() => setShowCreateDialog(false)}>
            <div className={styles.dialogContent} onClick={(e) => e.stopPropagation()}>
              <h3>Crear Usuario</h3>
              <form className={styles.dialogForm} onSubmit={(e) => { e.preventDefault(); handleCreate(); }}>
                <div className={styles.formGroup}>
                  <label htmlFor="create-email">Email</label>
                  <input
                    id="create-email"
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                    placeholder="usuario@ejemplo.com"
                    required
                  />
                </div>
                <div className={styles.formGroup}>
                  <label htmlFor="create-username">Nombre de usuario</label>
                  <input
                    id="create-username"
                    type="text"
                    value={formData.username}
                    onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                    placeholder="usuario123"
                    required
                  />
                </div>
                <div className={styles.formGroup}>
                  <label htmlFor="create-role">Rol</label>
                  <select
                    id="create-role"
                    value={formData.role}
                    onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                  >
                    <option value="user">Usuario</option>
                    <option value="admin">Administrador</option>
                  </select>
                </div>
                <div className={styles.checkboxGroup}>
                  <input
                    id="create-active"
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                  />
                  <label htmlFor="create-active">Usuario activo</label>
                </div>
                <div className={styles.dialogActions}>
                  <button
                    type="button"
                    className={`${styles.dialogBtn} ${styles.secondary}`}
                    onClick={() => setShowCreateDialog(false)}
                  >
                    Cancelar
                  </button>
                  <button
                    type="submit"
                    className={`${styles.dialogBtn} ${styles.primary}`}
                    disabled={createUser.isPending}
                  >
                    {createUser.isPending ? "Creando..." : "Crear usuario"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Diálogo: Editar usuario */}
        {showEditDialog && editingUserId && (
          <div className={styles.dialogOverlay} onClick={() => { setShowEditDialog(false); setEditingUserId(null); }}>
            <div className={styles.dialogContent} onClick={(e) => e.stopPropagation()}>
              <h3>Editar Usuario</h3>
              <form className={styles.dialogForm} onSubmit={(e) => { e.preventDefault(); handleUpdate(); }}>
                <div className={styles.formGroup}>
                  <label htmlFor="edit-email">Email</label>
                  <input
                    id="edit-email"
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                    required
                  />
                </div>
                <div className={styles.formGroup}>
                  <label htmlFor="edit-username">Nombre de usuario</label>
                  <input
                    id="edit-username"
                    type="text"
                    value={formData.username}
                    onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                    required
                  />
                </div>
                <div className={styles.formGroup}>
                  <label htmlFor="edit-role">Rol</label>
                  <select
                    id="edit-role"
                    value={formData.role}
                    onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                  >
                    <option value="user">Usuario</option>
                    <option value="admin">Administrador</option>
                  </select>
                </div>
                <div className={styles.checkboxGroup}>
                  <input
                    id="edit-active"
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                  />
                  <label htmlFor="edit-active">Usuario activo</label>
                </div>
                <div className={styles.dialogActions}>
                  <button
                    type="button"
                    className={`${styles.dialogBtn} ${styles.secondary}`}
                    onClick={() => { setShowEditDialog(false); setEditingUserId(null); }}
                  >
                    Cancelar
                  </button>
                  <button
                    type="submit"
                    className={`${styles.dialogBtn} ${styles.primary}`}
                    disabled={updateUser.isPending}
                  >
                    {updateUser.isPending ? "Guardando..." : "Guardar cambios"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

type UserType = {
  id: string;
  email: string;
  username: string;
  role: string;
  is_active: boolean;
  created_at?: string | null;
};
"use client";
import AdminLayout from "@/components/AdminLayout";
export const dynamic = 'force-dynamic'
import { useState } from "react";
import {
  Film,
  Tv,
  RefreshCw,
  Sparkles,
  Download,
  User,
  UserPlus,
  Edit2,
  Trash2,
  Save,
  X,
} from "lucide-react";
import { useAuthStore } from '@/stores/authStore';
import {
  useUsers,
  useUser,
  useCreateUser,
  useUpdateUser,
} from "@/components/useUsers";

const statCards = [
  { title: "Películas", subtitle: "En catálogo", value: 142, icon: Film },
  { title: "Series", subtitle: "En catálogo", value: 38, icon: Tv },
  { title: "Usuarios", subtitle: "Registrados", value: 1210, icon: RefreshCw },
  { title: "Jobs activos", subtitle: "Optimizando", value: 0, icon: Sparkles },
  { title: "Downloads", subtitle: "Activos", value: 3, icon: Download },
];

interface UserFormData {
  email: string;
  username: string;
  role: string;
  is_active: boolean;
}

export default function AdminManagePage() {
  const { user } = useAuthStore();
  const displayName = user?.username || user?.email || 'Usuario';
  const userEmail = user?.email || '';

  const { data: usersPage, isLoading: usersLoading, error: usersError } = useUsers(20, 0);
  const users = usersPage?.items ?? [];

  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showEditDialog, setShowEditDialog] = useState(false);
  const [editingUserId, setEditingUserId] = useState<string | null>(null);
  const [formData, setFormData] = useState<UserFormData>({
    email: '',
    username: '',
    role: 'user',
    is_active: true,
  });

  const createUser = useCreateUser();
  const updateUser = useUpdateUser();

  const usersToShow = editingUserId
    ? users.filter(u => u.id === editingUserId)
    : users;

  const openCreateDialog = () => {
    setFormData({ email: '', username: '', role: 'user', is_active: true });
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
    } catch (error) {
      console.error('Error creando usuario:', error);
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
    } catch (error) {
      console.error('Error actualizando usuario:', error);
    }
  };

  return (
    <AdminLayout>
      <div className="space-y-8">
        {/* Page topbar */}
        <div className="page-topbar">
          <div className="page-topbar-left">
            <h1 className="flex items-center gap-3 text-3xl font-playfair font-bold text-amber-100">
              <RefreshCw size={24} className="text-amber-300" />
              Panel de Administración
            </h1>
            <p className="text-slate-400">{userEmail || displayName}</p>
          </div>
          <div className="page-topbar-right flex items-center gap-4">
            <button className="refresh-btn flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-slate-900 to-slate-950 border border-amber-900-30 text-amber-200 hover:bg-amber-900-20 hover:text-amber-300 transition-colors">
              <RefreshCw size={16} className="animate-spin" />
              Actualizar
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-8">
          {statCards.map(s => (
            <div key={s.title} className="flex-1 min-w-[160px] bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
              <div className="stat-icon w-10 h-10 mx-auto rounded-lg bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center mb-3">
                <s.icon size={22} className="text-slate-950" />
              </div>
              <h3 className="text-3xl font-black text-amber-100">{s.value}</h3>
              <p className="font-medium text-slate-200 mt-1">{s.title}</p>
              <p className="text-xs text-slate-500">{s.subtitle}</p>
            </div>
          ))}
        </div>

        <div className="admin-section">
          <h2 className="text-xl font-bold text-amber-100 mb-4 flex items-center gap-2"><Download size={16} /> Estado de Servicios</h2>
          <div className="flex flex-wrap gap-6">
            {["Transmission", "Base de Datos", "Disco", "Prowlarr", "Jackett", "FFmpeg API"].map(s => (
              <div key={s} className="flex-1 min-w-[140px] p-4 bg-slate-900 border border-white-7 rounded-none shadow-md flex items-center justify-between">
                <strong className="text-slate-200">{s}</strong>
                <span className="service-dot w-2 h-2 rounded-full bg-amber-400 animate-pulse"></span>
              </div>
            ))}
          </div>
        </div>

        <div className="admin-section">
          <h2 className="text-xl font-bold text-amber-100 mb-4 flex items-center gap-2"><Tv size={16} /> Optimizaciones</h2>
          <div className="tabs flex border-b border-amber-900-30 mb-4 gap-2">
            <button className="tab-btn px-4 py-2 rounded-t-xl bg-amber-900-20 text-amber-200 font-medium">Activos</button>
            <button className="tab-btn px-4 py-2 rounded-t-xl text-slate-400 hover:text-amber-200 transition-colors">Historial</button>
          </div>
          <div className="jobs-list text-center py-12 text-slate-400">
            <p>Sin jobs activos.</p>
          </div>
        </div>

        {/* Usuarios */}
        <div className="admin-section">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold text-amber-100 flex items-center gap-2">
              <User size={16} /> Usuarios
            </h2>
            <div className="flex items-center gap-2">
              <button
                onClick={openCreateDialog}
                className="px-4 py-2 bg-cine-accent text-[#0b0b10] font-semibold text-sm rounded-none hover:opacity-90 transition-colors flex items-center gap-1"
              >
                <UserPlus size={14} /> Nuevo usuario
              </button>
            </div>
          </div>

          {usersLoading && (
            <div className="flex flex-col items-center justify-center py-20">
              <p className="text-cine-secondary-70">Cargando usuarios...</p>
            </div>
          )}

          {usersError && (
            <div className="flex flex-col items-center justify-center py-20 text-red-500">
              <p>Error cargando usuarios</p>
            </div>
          )}

          {!usersLoading && !usersError && (
            <div className="table-wrap">
              <table className="data-table">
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
                <tbody>
                  {users.length === 0 ? (
                    <tr><td colSpan={7} className="empty-state">Sin usuarios registrados.</td></tr>
                  ) : (
                    users.map((u) => (
                      <tr key={u.id} className="hover:bg-cine-secondary-5 transition">
                        <td className="px-4 py-3 text-cine-secondary-70 text-sm font-mono">{u.id}</td>
                        <td className="px-4 py-3 text-cine-secondary text-sm">{u.username}</td>
                        <td className="px-4 py-3 text-cine-secondary text-sm">{u.email}</td>
                        <td className="px-4 py-3 text-sm">
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                            u.role === 'admin' ? 'bg-cine-accent-10 text-cine-accent' : 'bg-cine-secondary-10 text-cine-secondary'
                          }`}>
                            {u.role}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-sm">
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                            u.is_active ? 'bg-green-500/10 text-green-500' : 'bg-red-500/10 text-red-500'
                          }`}>
                            {u.is_active ? 'Activo' : 'Inactivo'}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-cine-secondary-50 text-xs">
                          {u.created_at ? new Date(u.created_at).toLocaleDateString('es-ES') : '-'}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button
                            onClick={() => openEditDialog(u)}
                            className="p-2 text-slate-400 hover:text-amber-400 transition-colors"
                            title="Editar"
                          >
                            <Edit2 size={14} />
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Diálogo: Crear usuario */}
        {showCreateDialog && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
            <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-2xl w-full max-w-md">
              <h3 className="text-xl font-bold text-amber-100 mb-4">Crear Usuario</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Email</label>
                  <input
                    type="email"
                    value={formData.email}
                    onChange={e => setFormData({ ...formData, email: e.target.value })}
                    className="w-full bg-slate-800 border border-white-7 rounded-none px-3 py-2 text-slate-100 focus:border-amber-400 focus:outline-none"
                    placeholder="usuario@ejemplo.com"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Nombre de usuario</label>
                  <input
                    type="text"
                    value={formData.username}
                    onChange={e => setFormData({ ...formData, username: e.target.value })}
                    className="w-full bg-slate-800 border border-white-7 rounded-none px-3 py-2 text-slate-100 focus:border-amber-400 focus:outline-none"
                    placeholder="usuario123"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Rol</label>
                  <select
                    value={formData.role}
                    onChange={e => setFormData({ ...formData, role: e.target.value })}
                    className="w-full bg-slate-800 border border-white-7 rounded-none px-3 py-2 text-slate-100 focus:border-amber-400 focus:outline-none"
                  >
                    <option value="user">Usuario</option>
                    <option value="admin">Administrador</option>
                  </select>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={e => setFormData({ ...formData, is_active: e.target.checked })}
                    className="rounded bg-slate-800 border-white-7 text-amber-500 focus:ring-amber-500"
                  />
                  <label className="text-sm text-slate-300">Usuario activo</label>
                </div>
              </div>
              <div className="mt-6 flex gap-2 justify-end">
                <button
                  onClick={() => setShowCreateDialog(false)}
                  className="px-4 py-2 text-slate-400 hover:text-white transition-colors text-sm"
                >
                  Cancelar
                </button>
                <button
                  onClick={handleCreate}
                  disabled={createUser.isPending}
                  className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm rounded-none transition-colors disabled:opacity-50"
                >
                  {createUser.isPending ? 'Creando...' : 'Crear usuario'}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Diálogo: Editar usuario */}
        {showEditDialog && editingUserId && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
            <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-2xl w-full max-w-md">
              <h3 className="text-xl font-bold text-amber-100 mb-4">Editar Usuario</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Email</label>
                  <input
                    type="email"
                    value={formData.email}
                    onChange={e => setFormData({ ...formData, email: e.target.value })}
                    className="w-full bg-slate-800 border border-white-7 rounded-none px-3 py-2 text-slate-100 focus:border-amber-400 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Nombre de usuario</label>
                  <input
                    type="text"
                    value={formData.username}
                    onChange={e => setFormData({ ...formData, username: e.target.value })}
                    className="w-full bg-slate-800 border border-white-7 rounded-none px-3 py-2 text-slate-100 focus:border-amber-400 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Rol</label>
                  <select
                    value={formData.role}
                    onChange={e => setFormData({ ...formData, role: e.target.value })}
                    className="w-full bg-slate-800 border border-white-7 rounded-none px-3 py-2 text-slate-100 focus:border-amber-400 focus:outline-none"
                  >
                    <option value="user">Usuario</option>
                    <option value="admin">Administrador</option>
                  </select>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={e => setFormData({ ...formData, is_active: e.target.checked })}
                    className="rounded bg-slate-800 border-white-7 text-amber-500 focus:ring-amber-500"
                  />
                  <label className="text-sm text-slate-300">Usuario activo</label>
                </div>
              </div>
              <div className="mt-6 flex gap-2 justify-end">
                <button
                  onClick={() => { setShowEditDialog(false); setEditingUserId(null); }}
                  className="px-4 py-2 text-slate-400 hover:text-white transition-colors text-sm"
                >
                  Cancelar
                </button>
                <button
                  onClick={handleUpdate}
                  disabled={updateUser.isPending}
                  className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm rounded-none transition-colors disabled:opacity-50"
                >
                  {updateUser.isPending ? 'Guardando...' : 'Guardar cambios'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AdminLayout>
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

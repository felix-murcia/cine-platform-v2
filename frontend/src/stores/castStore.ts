import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

interface CastState {
  /** Dispositivos a los que se está emitiendo desde esta pestaña. */
  casting: Record<string, boolean>
  setCasting: (device: string, active: boolean) => void
}

/** En sessionStorage: sobrevive a cerrar la ventana y a recargar, no a la pestaña. */
export const useCastStore = create<CastState>()(
  persist(
    (set) => ({
      casting: {},
      setCasting: (device, active) =>
        set((state) => ({ casting: { ...state.casting, [device]: active } })),
    }),
    { name: 'cine-cast', storage: createJSONStorage(() => sessionStorage) },
  ),
)

"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter, useParams } from "next/navigation";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { Loader2, AlertCircle, CheckCircle } from "lucide-react";

type Mode = "create" | "edit";

interface MovieFormData {
  title: string;
  year: string;
  poster: string;
  plot: string;
  genre: string;
  director: string;
}

interface MovieFormProps {
  initialData?: MovieFormData;
}

export function MovieForm({ initialData }: MovieFormProps) {
  const router = useRouter();
  const params = useParams();
  const queryClient = useQueryClient();

  const mode: Mode = params.id ? "edit" : "create";
  const movieId = params.id as string | undefined;

  const [formData, setFormData] = useState<MovieFormData>({
    title: "",
    year: "",
    poster: "",
    plot: "",
    genre: "",
    director: "",
  });
  // Track which fields the user has interacted with (for edit mode: send "" to clear)
  const [touchedFields, setTouchedFields] = useState<Set<keyof MovieFormData>>(new Set());
  const [errors, setErrors] = useState<Partial<MovieFormData>>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  // Load initial data for edit mode
  useEffect(() => {
    if (mode === "edit" && initialData) {
      setFormData(initialData);
      // Reset touched fields on new initial data
      setTouchedFields(new Set());
    }
  }, [mode, initialData]);

  const validate = useCallback((data: MovieFormData) => {
    const newErrors: Partial<MovieFormData> = {};

    if (!data.title.trim()) {
      newErrors.title = "El título es obligatorio";
    }

    if (data.year) {
      const yearNum = parseInt(data.year, 10);
      if (isNaN(yearNum) || yearNum < 1888 || yearNum > 2100) {
        newErrors.year = "Año inválido (1888–2100)";
      }
    }

    if (data.poster) {
      try {
        new URL(data.poster);
      } catch {
        newErrors.poster = "URL inválida";
      }
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  }, []);

  const buildPayload = useCallback((data: MovieFormData) => {
    const payload: Record<string, string | number> = {};

    if (data.title.trim()) payload.title = data.title.trim();
    if (data.year.trim()) payload.year = parseInt(data.year, 10);
    if (data.poster.trim()) payload.poster = data.poster.trim();

    // In edit mode: send "" for touched empty fields to clear them; omit untouched fields
    // In create mode: omit empty fields
    const isEdit = mode === "edit";
    const fields = [
      { key: "plot", value: data.plot.trim() },
      { key: "genre", value: data.genre.trim() },
      { key: "director", value: data.director.trim() },
    ];

    fields.forEach(({ key, value }) => {
      const touched = touchedFields.has(key as keyof MovieFormData);
      if (value) {
        payload[key] = value;
      } else if (isEdit && touched) {
        payload[key] = ""; // User explicitly cleared this field
      }
      // If create or edit but untouched and empty: omit
    });

    return payload;
  }, [mode, Array.from(touchedFields)]);

  const { mutate: submit, isPending } = useMutation({
    mutationFn: async (payload: Record<string, string | number>) => {
      if (mode === "create") {
        return apiClient.post("/catalog/movies", payload);
      } else {
        return apiClient.put(`/catalog/movies/${movieId}`, payload);
      }
    },
    onSuccess: () => {
      setSubmitted(true);
      queryClient.invalidateQueries({ queryKey: ["admin-movies"] });
      queryClient.invalidateQueries({ queryKey: ["catalog"] });
      queryClient.invalidateQueries({ queryKey: ["movies"] });
      setTimeout(() => router.push("/admin/catalog"), 500);
    },
    onError: (err: any) => {
      const msg = err?.response?.data?.detail || err?.message || "Error al guardar";
      setServerError(msg);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setServerError(null);
    setSubmitted(false);

    if (!validate(formData)) return;

    const payload = buildPayload(formData);
    submit(payload);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    // Mark field as touched (for edit mode: send "" to clear)
    setTouchedFields((prev) => new Set(Array.from(prev).concat(name as keyof MovieFormData)));
    if (errors[name as keyof MovieFormData]) {
      setErrors((prev) => ({ ...prev, [name]: undefined }));
    }
    if (serverError) setServerError(null);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6" noValidate>
      {serverError && (
        <div className="flex items-center gap-3 p-4 bg-red-900/30 border border-red-600/50 rounded-lg">
          <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
          <p className="text-red-300">{serverError}</p>
        </div>
      )}

      {submitted && !isPending && (
        <div className="flex items-center gap-3 p-4 bg-green-900/30 border border-green-600/50 rounded-lg">
          <CheckCircle className="w-5 h-5 text-green-400 flex-shrink-0" />
          <p className="text-green-300">
            {mode === "create" ? "Película creada" : "Película actualizada"} correctamente. Redirigiendo...
          </p>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="md:col-span-2">
          <label htmlFor="title" className="block text-sm font-medium text-slate-300 mb-1">
            Título <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="title"
            name="title"
            value={formData.title}
            onChange={handleChange}
            className={`w-full bg-slate-900 border rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500 transition-colors ${
              errors.title ? "border-red-500" : "border-white-7"
            }`}
            placeholder="Ej. El Padrino"
            autoFocus
            disabled={isPending}
          />
          {errors.title && (
            <p className="mt-1 text-sm text-red-400">{errors.title}</p>
          )}
        </div>

        <div>
          <label htmlFor="year" className="block text-sm font-medium text-slate-300 mb-1">
            Año
          </label>
          <input
            type="number"
            id="year"
            name="year"
            value={formData.year}
            onChange={handleChange}
            min="1888"
            max="2100"
            className={`w-full bg-slate-900 border rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500 transition-colors ${
              errors.year ? "border-red-500" : "border-white-7"
            }`}
            placeholder="2024"
            disabled={isPending}
          />
          {errors.year && <p className="mt-1 text-sm text-red-400">{errors.year}</p>}
        </div>

        <div>
          <label htmlFor="poster" className="block text-sm font-medium text-slate-300 mb-1">
            Poster (URL)
          </label>
          <input
            type="url"
            id="poster"
            name="poster"
            value={formData.poster}
            onChange={handleChange}
            className={`w-full bg-slate-900 border rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500 transition-colors ${
              errors.poster ? "border-red-500" : "border-white-7"
            }`}
            placeholder="https://ejemplo.com/poster.jpg"
            disabled={isPending}
          />
          {errors.poster && <p className="mt-1 text-sm text-red-400">{errors.poster}</p>}
        </div>

        <div className="md:col-span-2">
          <label htmlFor="plot" className="block text-sm font-medium text-slate-300 mb-1">
            Sinopsis
          </label>
          <textarea
            id="plot"
            name="plot"
            value={formData.plot}
            onChange={handleChange}
            rows={4}
            className="w-full bg-slate-900 border border-white-7 rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500 transition-colors resize-y"
            placeholder="Breve descripción de la película..."
            disabled={isPending}
          />
        </div>

        <div className="md:col-span-2">
          <label htmlFor="genre" className="block text-sm font-medium text-slate-300 mb-1">
            Género
          </label>
          <input
            type="text"
            id="genre"
            name="genre"
            value={formData.genre}
            onChange={handleChange}
            className="w-full bg-slate-900 border border-white-7 rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500 transition-colors"
            placeholder="Drama, Crimen"
            disabled={isPending}
          />
        </div>

        <div className="md:col-span-2">
          <label htmlFor="director" className="block text-sm font-medium text-slate-300 mb-1">
            Director
          </label>
          <input
            type="text"
            id="director"
            name="director"
            value={formData.director}
            onChange={handleChange}
            className="w-full bg-slate-900 border border-white-7 rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500 transition-colors"
            placeholder="Francis Ford Coppola"
            disabled={isPending}
          />
        </div>
      </div>

      <div className="flex items-center gap-4 pt-4 border-t border-white-7">
        <button
          type="submit"
          disabled={isPending || submitted}
          className="flex items-center gap-2 px-6 py-2.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-white font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isPending ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" />
              Guardando...
            </>
          ) : (
            mode === "create"
              ? "Crear película"
              : "Actualizar película"
          )}
        </button>
        <button
          type="button"
          onClick={() => router.push("/admin/catalog")}
          disabled={isPending}
          className="px-6 py-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-medium transition-colors disabled:opacity-50"
        >
          Cancelar
        </button>
      </div>
    </form>
  );
}
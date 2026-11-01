"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter, useParams } from "next/navigation";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { Loader2, AlertCircle, CheckCircle, ChevronDown, ChevronRight } from "lucide-react";

type Mode = "create" | "edit";

export interface MovieFormData {
  title: string;
  year: string;
  poster: string;
  plot: string;
  genre: string;
  director: string;
  imdb_id: string;
  actors: string;
  imdb_rating: string;
  runtime: string;
  language: string;
  country: string;
  awards: string;
  box_office: string;
  production: string;
  thumbnail: string;
  duration: string;
  size: string;
  metadata_source: string;
}

/**
 * Campos de infraestructura: solo lectura.
 * Modifican ruta de archivo, códec o perfil de optimización; editarlos desde
 * la UI puede romper el streaming de una película ya indexada.
 */
export interface MovieInfrastructure {
  path?: string | null;
  filename?: string | null;
  codec?: string | null;
  resolution?: string | null;
  is_optimized?: boolean | null;
  optimized_profile?: string | null;
}

interface MovieFormProps {
  initialData?: Partial<MovieFormData>;
  infrastructure?: MovieInfrastructure;
}

const EMPTY_FORM: MovieFormData = {
  title: "",
  year: "",
  poster: "",
  plot: "",
  genre: "",
  director: "",
  imdb_id: "",
  actors: "",
  imdb_rating: "",
  runtime: "",
  language: "",
  country: "",
  awards: "",
  box_office: "",
  production: "",
  thumbnail: "",
  duration: "",
  size: "",
  metadata_source: "",
};

// Campos de texto editables ("" en edición borra el valor)
const TEXT_FIELDS: (keyof MovieFormData)[] = [
  "poster",
  "plot",
  "genre",
  "director",
  "imdb_id",
  "actors",
  "language",
  "country",
  "awards",
  "box_office",
  "production",
  "thumbnail",
  "metadata_source",
];

// Campos numéricos editables. En edición, un campo vaciado se envía como
// `null` para borrar el valor en el backend (R-32).
const NUMERIC_FIELDS: { key: keyof MovieFormData; float: boolean }[] = [
  { key: "year", float: false },
  { key: "imdb_rating", float: true },
  { key: "runtime", float: false },
  { key: "duration", float: false },
  { key: "size", float: false },
];

export function MovieForm({ initialData, infrastructure }: MovieFormProps) {
  const router = useRouter();
  const params = useParams();
  const queryClient = useQueryClient();

  const mode: Mode = params.id ? "edit" : "create";
  const movieId = params.id as string | undefined;

  const [formData, setFormData] = useState<MovieFormData>({ ...EMPTY_FORM });
  // Track which fields the user has interacted with (edit mode: "" or null clears)
  const [touchedFields, setTouchedFields] = useState<Set<keyof MovieFormData>>(new Set());
  const [errors, setErrors] = useState<Partial<Record<keyof MovieFormData, string>>>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const [advancedOpen, setAdvancedOpen] = useState(false);

  // Load initial data for edit mode
  useEffect(() => {
    if (mode === "edit" && initialData) {
      setFormData((prev) => ({ ...prev, ...initialData }));
      // Reset touched fields on new initial data
      setTouchedFields(new Set());
    }
  }, [mode, initialData]);

  const validate = useCallback((data: MovieFormData) => {
    const newErrors: Partial<Record<keyof MovieFormData, string>> = {};

    if (!data.title.trim()) {
      newErrors.title = "El título es obligatorio";
    }

    if (data.year.trim()) {
      const yearNum = parseInt(data.year, 10);
      if (isNaN(yearNum) || yearNum < 1888 || yearNum > 2100) {
        newErrors.year = "Año inválido (1888–2100)";
      }
    }

    if (data.poster.trim()) {
      try {
        new URL(data.poster);
      } catch {
        newErrors.poster = "URL inválida";
      }
    }

    if (data.thumbnail.trim()) {
      try {
        new URL(data.thumbnail);
      } catch {
        newErrors.thumbnail = "URL inválida";
      }
    }

    if (data.imdb_rating.trim()) {
      const rating = parseFloat(data.imdb_rating);
      if (isNaN(rating) || rating < 0 || rating > 10) {
        newErrors.imdb_rating = "Puntuación IMDb inválida (0–10)";
      }
    }

    const runtime = parseInt(data.runtime, 10);
    if (data.runtime.trim() && (isNaN(runtime) || runtime < 0)) {
      newErrors.runtime = "Runtime inválido (minutos)";
    }

    const duration = parseInt(data.duration, 10);
    if (data.duration.trim() && (isNaN(duration) || duration < 0)) {
      newErrors.duration = "Duración inválida (segundos)";
    }

    const size = parseInt(data.size, 10);
    if (data.size.trim() && (isNaN(size) || size < 0)) {
      newErrors.size = "Tamaño inválido (bytes)";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  }, []);

  const buildPayload = useCallback((data: MovieFormData) => {
    const payload: Record<string, string | number | null> = {};
    const isEdit = mode === "edit";

    if (data.title.trim()) payload.title = data.title.trim();

    // Numéricos: se envían si tienen valor. En edición, un campo tocado y
    // vaciado se envía como null para borrarlo (R-32). No tocado se omite.
    NUMERIC_FIELDS.forEach(({ key, float }) => {
      const raw = String(data[key] ?? "").trim();
      if (!raw) {
        if (isEdit && touchedFields.has(key)) payload[key] = null;
        return;
      }
      payload[key] = float ? parseFloat(raw) : parseInt(raw, 10);
    });

    // Texto: en edición, campo tocado y vacío -> "" (el usuario lo borró).
    TEXT_FIELDS.forEach((key) => {
      const value = String(data[key] ?? "").trim();
      if (value) {
        payload[key] = value;
      } else if (isEdit && touchedFields.has(key)) {
        payload[key] = ""; // User explicitly cleared this field
      }
      // If create or edit but untouched and empty: omit
    });

    return payload;
  }, [mode, Array.from(touchedFields)]);

  const { mutate: submit, isPending } = useMutation({
    mutationFn: async (payload: Record<string, string | number | null>) => {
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

  const inputClass = (hasError?: boolean) =>
    `w-full bg-slate-900 border rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500 transition-colors ${
      hasError ? "border-red-500" : "border-white-7"
    }`;

  const plainInputClass =
    "w-full bg-slate-900 border border-white-7 rounded-lg px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500 transition-colors";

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
            className={inputClass(!!errors.title)}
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
            className={inputClass(!!errors.year)}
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
            className={inputClass(!!errors.poster)}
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
            className={`${plainInputClass} resize-y`}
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
            className={plainInputClass}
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
            className={plainInputClass}
            placeholder="Francis Ford Coppola"
            disabled={isPending}
          />
        </div>
      </div>

      {/* Campos avanzados (colapsables) */}
      <div className="border border-white-7 rounded-lg">
        <button
          type="button"
          id="advanced-fields-toggle"
          aria-expanded={advancedOpen}
          aria-controls="advanced-fields"
          onClick={() => setAdvancedOpen((open) => !open)}
          className="w-full flex items-center justify-between gap-2 px-4 py-3 text-left text-sm font-medium text-slate-300 hover:text-white transition-colors"
        >
          <span className="flex items-center gap-2">
            {advancedOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
            Campos avanzados
          </span>
          <span className="text-xs text-slate-500">
            {advancedOpen ? "Ocultar" : "Mostrar"}
          </span>
        </button>

        {advancedOpen && (
          <div id="advanced-fields" className="grid gap-4 md:grid-cols-2 px-4 pb-4 pt-1">
            <div>
              <label htmlFor="imdb_id" className="block text-sm font-medium text-slate-300 mb-1">
                IMDb ID
              </label>
              <input
                type="text"
                id="imdb_id"
                name="imdb_id"
                value={formData.imdb_id}
                onChange={handleChange}
                className={plainInputClass}
                placeholder="tt0068646"
                disabled={isPending}
              />
            </div>

            <div>
              <label htmlFor="imdb_rating" className="block text-sm font-medium text-slate-300 mb-1">
                Puntuación IMDb
              </label>
              <input
                type="number"
                id="imdb_rating"
                name="imdb_rating"
                value={formData.imdb_rating}
                onChange={handleChange}
                step="0.1"
                min="0"
                max="10"
                className={inputClass(!!errors.imdb_rating)}
                placeholder="8.7"
                disabled={isPending}
              />
              {errors.imdb_rating && (
                <p className="mt-1 text-sm text-red-400">{errors.imdb_rating}</p>
              )}
            </div>

            <div className="md:col-span-2">
              <label htmlFor="actors" className="block text-sm font-medium text-slate-300 mb-1">
                Reparto
              </label>
              <input
                type="text"
                id="actors"
                name="actors"
                value={formData.actors}
                onChange={handleChange}
                className={plainInputClass}
                placeholder="Marlon Brando, Al Pacino"
                disabled={isPending}
              />
            </div>

            <div>
              <label htmlFor="runtime" className="block text-sm font-medium text-slate-300 mb-1">
                Runtime (min)
              </label>
              <input
                type="number"
                id="runtime"
                name="runtime"
                value={formData.runtime}
                onChange={handleChange}
                min="0"
                className={inputClass(!!errors.runtime)}
                placeholder="175"
                disabled={isPending}
              />
              {errors.runtime && (
                <p className="mt-1 text-sm text-red-400">{errors.runtime}</p>
              )}
            </div>

            <div>
              <label htmlFor="language" className="block text-sm font-medium text-slate-300 mb-1">
                Idioma
              </label>
              <input
                type="text"
                id="language"
                name="language"
                value={formData.language}
                onChange={handleChange}
                className={plainInputClass}
                placeholder="en, es, fr"
                disabled={isPending}
              />
            </div>

            <div>
              <label htmlFor="country" className="block text-sm font-medium text-slate-300 mb-1">
                País
              </label>
              <input
                type="text"
                id="country"
                name="country"
                value={formData.country}
                onChange={handleChange}
                className={plainInputClass}
                placeholder="US"
                disabled={isPending}
              />
            </div>

            <div>
              <label htmlFor="production" className="block text-sm font-medium text-slate-300 mb-1">
                Productora
              </label>
              <input
                type="text"
                id="production"
                name="production"
                value={formData.production}
                onChange={handleChange}
                className={plainInputClass}
                placeholder="Paramount Pictures"
                disabled={isPending}
              />
            </div>

            <div className="md:col-span-2">
              <label htmlFor="awards" className="block text-sm font-medium text-slate-300 mb-1">
                Premios
              </label>
              <input
                type="text"
                id="awards"
                name="awards"
                value={formData.awards}
                onChange={handleChange}
                className={plainInputClass}
                placeholder="3 Oscars"
                disabled={isPending}
              />
            </div>

            <div>
              <label htmlFor="box_office" className="block text-sm font-medium text-slate-300 mb-1">
                Recaudación
              </label>
              <input
                type="text"
                id="box_office"
                name="box_office"
                value={formData.box_office}
                onChange={handleChange}
                className={plainInputClass}
                placeholder="$250,000,000"
                disabled={isPending}
              />
            </div>

            <div>
              <label htmlFor="metadata_source" className="block text-sm font-medium text-slate-300 mb-1">
                Origen de metadatos
              </label>
              <input
                type="text"
                id="metadata_source"
                name="metadata_source"
                value={formData.metadata_source}
                onChange={handleChange}
                className={plainInputClass}
                placeholder="local, tmdb, imdb"
                disabled={isPending}
              />
            </div>

            <div className="md:col-span-2">
              <label htmlFor="thumbnail" className="block text-sm font-medium text-slate-300 mb-1">
                Thumbnail (URL)
              </label>
              <input
                type="url"
                id="thumbnail"
                name="thumbnail"
                value={formData.thumbnail}
                onChange={handleChange}
                className={inputClass(!!errors.thumbnail)}
                placeholder="https://ejemplo.com/thumb.jpg"
                disabled={isPending}
              />
              {errors.thumbnail && (
                <p className="mt-1 text-sm text-red-400">{errors.thumbnail}</p>
              )}
            </div>

            <div>
              <label htmlFor="duration" className="block text-sm font-medium text-slate-300 mb-1">
                Duración del archivo (s)
              </label>
              <input
                type="number"
                id="duration"
                name="duration"
                value={formData.duration}
                onChange={handleChange}
                min="0"
                className={inputClass(!!errors.duration)}
                placeholder="7200"
                disabled={isPending}
              />
              {errors.duration && (
                <p className="mt-1 text-sm text-red-400">{errors.duration}</p>
              )}
            </div>

            <div>
              <label htmlFor="size" className="block text-sm font-medium text-slate-300 mb-1">
                Tamaño (bytes)
              </label>
              <input
                type="number"
                id="size"
                name="size"
                value={formData.size}
                onChange={handleChange}
                min="0"
                className={inputClass(!!errors.size)}
                placeholder="1500000000"
                disabled={isPending}
              />
              {errors.size && (
                <p className="mt-1 text-sm text-red-400">{errors.size}</p>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Infraestructura: solo lectura */}
      {infrastructure && (
        <div className="border border-white-7 rounded-lg p-4 space-y-4">
          <div>
            <h3 className="text-sm font-semibold text-slate-200">Infraestructura (solo lectura)</h3>
            <p className="mt-1 text-xs text-slate-500">
              Estos campos los gestiona el sistema. Modificarlos puede romper el streaming
              de una película ya indexada.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="md:col-span-2">
              <label htmlFor="path" className="block text-sm font-medium text-slate-300 mb-1">
                Ruta del archivo
              </label>
              <input
                type="text"
                id="path"
                name="path"
                value={infrastructure.path || ""}
                readOnly
                className={`${plainInputClass} opacity-70 cursor-not-allowed`}
                placeholder="Sin archivo asociado"
              />
            </div>

            <div>
              <label htmlFor="filename" className="block text-sm font-medium text-slate-300 mb-1">
                Nombre de archivo
              </label>
              <input
                type="text"
                id="filename"
                name="filename"
                value={infrastructure.filename || ""}
                readOnly
                className={`${plainInputClass} opacity-70 cursor-not-allowed`}
                placeholder="—"
              />
            </div>

            <div>
              <label htmlFor="codec" className="block text-sm font-medium text-slate-300 mb-1">
                Códec
              </label>
              <input
                type="text"
                id="codec"
                name="codec"
                value={infrastructure.codec || ""}
                readOnly
                className={`${plainInputClass} opacity-70 cursor-not-allowed`}
                placeholder="—"
              />
            </div>

            <div>
              <label htmlFor="resolution" className="block text-sm font-medium text-slate-300 mb-1">
                Resolución
              </label>
              <input
                type="text"
                id="resolution"
                name="resolution"
                value={infrastructure.resolution || ""}
                readOnly
                className={`${plainInputClass} opacity-70 cursor-not-allowed`}
                placeholder="—"
              />
            </div>

            <div>
              <label htmlFor="is_optimized" className="block text-sm font-medium text-slate-300 mb-1">
                Optimizado
              </label>
              <input
                type="text"
                id="is_optimized"
                name="is_optimized"
                value={infrastructure.is_optimized ? "Sí" : "No"}
                readOnly
                className={`${plainInputClass} opacity-70 cursor-not-allowed`}
              />
            </div>

            <div className="md:col-span-2">
              <label htmlFor="optimized_profile" className="block text-sm font-medium text-slate-300 mb-1">
                Perfil de optimización
              </label>
              <input
                type="text"
                id="optimized_profile"
                name="optimized_profile"
                value={infrastructure.optimized_profile || ""}
                readOnly
                className={`${plainInputClass} opacity-70 cursor-not-allowed`}
                placeholder="—"
              />
            </div>
          </div>
        </div>
      )}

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

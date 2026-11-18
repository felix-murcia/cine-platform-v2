"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { Search, Filter } from "lucide-react";

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  placeholder?: string;
}

export function SearchBar({ value, onChange, onSubmit, placeholder = "Buscar..." }: SearchBarProps) {
  return (
    <form onSubmit={onSubmit} className="flex gap-3">
      <div className="relative flex-1 max-w-md">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={18} />
        <input
          type="search"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className="w-full bg-slate-900 border border-white-7 rounded-lg pl-10 pr-4 py-2 text-white placeholder-slate-500 focus:outline-none focus:border-amber-400"
        />
      </div>
      <Filter className="text-slate-500" size={20} />
    </form>
  );
}
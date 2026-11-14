"use client";

import { useState } from "react";
import { Search, Download, Sparkles } from "lucide-react";
import styles from "./page.module.css";
import { SearchTab } from "./SearchTab";
import { DownloadsTab } from "./DownloadsTab";
import { OptimizationTab } from "./OptimizationTab";

type Tab = "buscar" | "descargas" | "optimizacion";

const TABS: { key: Tab; label: string }[] = [
  { key: "buscar", label: "Buscar" },
  { key: "descargas", label: "Descargas" },
  { key: "optimizacion", label: "Optimización" },
];

const TabIcons: Record<Tab, React.ElementType> = {
  buscar: Search,
  descargas: Download,
  optimizacion: Sparkles,
};

export default function DownloadsPage() {
  const [activeTab, setActiveTab] = useState<Tab>("buscar");

  return (
    <div className={styles.downloadsPage}>
      {/* Page topbar */}
      <div className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Contenido</span>
          <h1 className={styles.pageHeading}>Descargas y Optimización</h1>
        </div>
      </div>

      {/* Main Tabs (3 pestañas: Buscar, Descargas, Optimización) */}
      <div className={styles.dlTabs} role="tablist">
        {TABS.map((tab) => {
          const Icon = TabIcons[tab.key];
          return (
            <button
              key={tab.key}
              className={`${styles.dlTab} ${
                activeTab === tab.key ? styles.dlTabActive : ""
              }}`}
              onClick={() => setActiveTab(tab.key)}
              role="tab"
              aria-selected={activeTab === tab.key}
            >
              <Icon className={styles.tabIcon} />
              {tab.label}
            </button>
          );
        })}
      </div>

      <div className={styles.dlTabContent}>
        {activeTab === "buscar" && <SearchTab />}
        {activeTab === "descargas" && <DownloadsTab />}
        {activeTab === "optimizacion" && <OptimizationTab />}
      </div>
    </div>
  );
}

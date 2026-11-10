"use client"

import { DownloadsList } from "@/components/DownloadsList"
import styles from "../page.module.css"

export default function AdminDownloadsPage() {
  return (
    <div className={styles.page}>
      <header className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Descargas</span>
          <h1 className={styles.pageHeading}>Descargas activas</h1>
        </div>
      </header>

      <section className={styles.section}>
        <DownloadsList />
      </section>
    </div>
  )
}

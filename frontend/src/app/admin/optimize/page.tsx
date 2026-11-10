"use client"

import { OptimizationJobList } from "@/components/OptimizationJobList"
import styles from "../page.module.css"

export default function AdminOptimizePage() {
  return (
    <div className={styles.page}>
      <header className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Optimización</span>
          <h1 className={styles.pageHeading}>Trabajos de optimización</h1>
        </div>
      </header>

      <section className={styles.section}>
        <OptimizationJobList />
      </section>
    </div>
  )
}

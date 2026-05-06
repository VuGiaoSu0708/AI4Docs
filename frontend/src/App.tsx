import { Routes, Route } from "react-router-dom"
import { Layout } from "@/components/layout/Layout"
import { Dashboard } from "@/pages/Dashboard"
import { ProjectView } from "@/pages/ProjectView"
import { DocumentReader } from "@/pages/DocumentReader"
import { TaskMonitor } from "@/pages/TaskMonitor"
import { SettingsPage } from "@/pages/SettingsPage"
import { StorageAuditPage } from "@/pages/StorageAuditPage"
import { CrawlerPage } from "@/pages/CrawlerPage"

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/projects" element={<ProjectView />} />
        <Route path="/projects/:projectId" element={<ProjectView />} />
        <Route path="/documents/:documentId" element={<DocumentReader />} />
        <Route path="/tasks" element={<TaskMonitor />} />
        <Route path="/crawler" element={<CrawlerPage />} />
        <Route path="/storage" element={<StorageAuditPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  )
}

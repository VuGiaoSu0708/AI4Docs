import { Link, useLocation } from "react-router-dom"
import { motion } from "framer-motion"
import {
  LayoutDashboard,
  FolderOpen,
  FileText,
  ListTodo,
  Globe,
  Settings,
  HardDrive,
  ChevronLeft,
  ChevronRight,
} from "lucide-react"
import { cn } from "@/lib/utils"
import { useSidebar } from "@/hooks/useSidebar"

const navItems = [
  { path: "/", label: "Dashboard", icon: LayoutDashboard },
  { path: "/projects", label: "Projects", icon: FolderOpen },
  { path: "/tasks", label: "Tasks", icon: ListTodo },
  { path: "/crawler", label: "Crawler", icon: Globe },
  { path: "/storage", label: "Storage", icon: HardDrive },
  { path: "/settings", label: "Settings", icon: Settings },
]

export function Sidebar() {
  const location = useLocation()
  const { isExpanded, toggle, width } = useSidebar()

  return (
    <motion.aside
      initial={false}
      animate={{ width }}
      transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
      className="fixed left-0 top-0 z-40 h-screen border-r bg-card shadow-sm flex flex-col"
    >
      {/* Logo */}
      <div className="flex h-14 items-center border-b px-4">
        <FileText className="h-6 w-6 shrink-0 text-accent" />
        <motion.span
          initial={false}
          animate={{ opacity: isExpanded ? 1 : 0, width: isExpanded ? 'auto' : 0 }}
          transition={{ duration: 0.2, delay: isExpanded ? 0.1 : 0 }}
          className="ml-3 text-lg font-bold whitespace-nowrap overflow-hidden"
        >
          AI4Docs
        </motion.span>
      </div>

      {/* Toggle Button */}
      <button
        onClick={toggle}
        className="absolute -right-3 top-16 flex h-6 w-6 items-center justify-center rounded-full bg-accent text-white shadow-md hover:bg-accent-hover transition-colors z-50"
      >
        {isExpanded ? <ChevronLeft className="h-3 w-3" /> : <ChevronRight className="h-3 w-3" />}
      </button>

      {/* Navigation */}
      <nav className="flex-1 space-y-1 p-3">
        {navItems.map((item) => {
          const isActive = location.pathname === item.path || location.pathname.startsWith(item.path + '/')
          return (
            <Link
              key={item.path}
              to={item.path}
              className={cn(
                "flex items-center rounded-lg px-3 py-3 text-sm font-medium transition-colors relative group",
                isActive
                  ? "bg-accent/10 text-accent"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              )}
            >
              <item.icon className="h-5 w-5 shrink-0" />
              <motion.span
                initial={false}
                animate={{ opacity: isExpanded ? 1 : 0, width: isExpanded ? 'auto' : 0 }}
                transition={{ duration: 0.2, delay: isExpanded ? 0.1 : 0 }}
                className="ml-3 whitespace-nowrap overflow-hidden"
              >
                {item.label}
              </motion.span>
              
              {/* Tooltip for collapsed mode */}
              {!isExpanded && (
                <div className="absolute left-full ml-2 px-2 py-1 bg-popover text-popover-foreground text-xs rounded-md shadow-md opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap z-50">
                  {item.label}
                </div>
              )}
            </Link>
          )
        })}
      </nav>

      {/* Bottom */}
      <div className="border-t p-4">
        <motion.div
          initial={false}
          animate={{ opacity: isExpanded ? 1 : 0 }}
          className="text-xs text-muted-foreground whitespace-nowrap"
        >
          AI4Docs v1.0.0
        </motion.div>
      </div>
    </motion.aside>
  )
}

import { Outlet, useLocation } from "react-router-dom"
import { motion, AnimatePresence } from "framer-motion"
import { Sidebar } from "./Sidebar"
import { Header } from "./Header"
import { BottomStatusBar } from "./BottomStatusBar"
import { useSidebar } from "@/hooks/useSidebar"
import { pageVariants, pageTransition } from "@/lib/animations"

export function Layout() {
  const { width } = useSidebar()
  const location = useLocation()

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar />
      
      <motion.div
        initial={false}
        animate={{ marginLeft: width }}
        transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
        className="flex flex-1 flex-col min-h-screen"
      >
        <Header />
        
        <main className="flex-1 p-6 lg:p-8 overflow-auto">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              variants={pageVariants}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={pageTransition}
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>

        <BottomStatusBar />
      </motion.div>
    </div>
  )
}

import { motion, AnimatePresence } from 'framer-motion'
import { toolbarVariants } from '@/lib/animations'
import { Search, BookOpen, Sparkles, FileText, Calculator, HelpCircle } from 'lucide-react'

interface FloatingToolbarProps {
  isVisible: boolean
  onAction: (action: string) => void
  position: { x: number; y: number }
}

const actions = [
  { id: 'semantic', icon: Search, label: 'Semantic' },
  { id: 'keyword', icon: BookOpen, label: 'Keyword' },
  { id: 'research', icon: Sparkles, label: 'Research' },
  { id: 'summarize', icon: FileText, label: 'Summarize' },
  { id: 'formula', icon: Calculator, label: 'Formula' },
  { id: 'ask', icon: HelpCircle, label: 'Ask' },
]

export function FloatingToolbar({ isVisible, onAction, position }: FloatingToolbarProps) {
  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          variants={toolbarVariants}
          initial="hidden"
          animate="visible"
          exit="exit"
          className="fixed z-50 flex gap-1 rounded-lg border border-border/50 bg-white/90 backdrop-blur-xl p-2 shadow-lg"
          style={{
            left: position.x,
            top: position.y,
            transform: 'translateX(-50%)',
          }}
        >
          {actions.map((action) => (
            <motion.button
              key={action.id}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => onAction(action.id)}
              className="flex flex-col items-center gap-1 rounded-md px-3 py-2 text-xs font-medium text-muted-foreground hover:bg-accent/10 hover:text-accent transition-colors"
            >
              <action.icon className="h-4 w-4" />
              <span>{action.label}</span>
            </motion.button>
          ))}
        </motion.div>
      )}
    </AnimatePresence>
  )
}

import { motion } from 'framer-motion'
import { fadeIn } from '@/lib/animations'
import { cn } from '@/lib/utils'

interface GlassmorphismPanelProps {
  children: React.ReactNode
  className?: string
}

export function GlassmorphismPanel({ children, className }: GlassmorphismPanelProps) {
  return (
    <motion.div
      variants={fadeIn}
      initial="initial"
      animate="animate"
      className={cn(
        'rounded-xl border border-white/20 bg-white/80 backdrop-blur-xl shadow-lg',
        className
      )}
    >
      {children}
    </motion.div>
  )
}

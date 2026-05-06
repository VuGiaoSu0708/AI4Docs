import { useState, useCallback, useEffect } from 'react'

type SidebarState = 'collapsed' | 'expanded'

export function useSidebar() {
  const [state, setState] = useState<SidebarState>(() => {
    const saved = localStorage.getItem('sidebar-state')
    return (saved as SidebarState) || 'collapsed'
  })

  const toggle = useCallback(() => {
    setState((prev) => {
      const next = prev === 'collapsed' ? 'expanded' : 'collapsed'
      localStorage.setItem('sidebar-state', next)
      return next
    })
  }, [])

  const expand = useCallback(() => {
    setState('expanded')
    localStorage.setItem('sidebar-state', 'expanded')
  }, [])

  const collapse = useCallback(() => {
    setState('collapsed')
    localStorage.setItem('sidebar-state', 'collapsed')
  }, [])

  const isExpanded = state === 'expanded'
  const isCollapsed = state === 'collapsed'
  const width = isExpanded ? 240 : 64

  // Keyboard shortcut: Ctrl/Cmd + B
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'b') {
        e.preventDefault()
        toggle()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [toggle])

  return { state, toggle, expand, collapse, isExpanded, isCollapsed, width }
}

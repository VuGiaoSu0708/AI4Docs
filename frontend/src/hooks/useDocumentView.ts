import { useState, useCallback } from 'react'

export type BilingualView = 'side-by-side' | 'stacked' | 'tabs' | 'interleaved'

interface DocumentViewState {
  bilingualView: BilingualView
  activeTab: 'original' | 'translated'
  showSectionNav: boolean
  showAgentPanel: boolean
}

export function useDocumentView() {
  const [state, setState] = useState<DocumentViewState>({
    bilingualView: 'side-by-side',
    activeTab: 'original',
    showSectionNav: true,
    showAgentPanel: false,
  })

  const setBilingualView = useCallback((view: BilingualView) => {
    setState((prev) => ({ ...prev, bilingualView: view }))
  }, [])

  const setActiveTab = useCallback((tab: 'original' | 'translated') => {
    setState((prev) => ({ ...prev, activeTab: tab }))
  }, [])

  const toggleSectionNav = useCallback(() => {
    setState((prev) => ({ ...prev, showSectionNav: !prev.showSectionNav }))
  }, [])

  const toggleAgentPanel = useCallback(() => {
    setState((prev) => ({ ...prev, showAgentPanel: !prev.showAgentPanel }))
  }, [])

  return {
    ...state,
    setBilingualView,
    setActiveTab,
    toggleSectionNav,
    toggleAgentPanel,
  }
}

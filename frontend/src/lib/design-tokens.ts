export const tokens = {
  colors: {
    light: {
      background: '#FAFBFC',
      surface: '#FFFFFF',
      'surface-hover': '#F3F4F6',
      border: '#E5E7EB',
      'text-primary': '#111827',
      'text-secondary': '#6B7280',
      'text-muted': '#9CA3AF',
      accent: '#2563EB',
      'accent-hover': '#1D4ED8',
      'accent-light': '#DBEAFE',
      success: '#10B981',
      warning: '#F59E0B',
      danger: '#EF4444',
      'formula-bg': '#FEF3C7',
    },
    dark: {
      background: '#0F172A',
      surface: '#1E293B',
      'surface-hover': '#334155',
      border: '#334155',
      'text-primary': '#F1F5F9',
      'text-secondary': '#94A3B8',
      'text-muted': '#64748B',
      accent: '#3B82F6',
      'accent-hover': '#2563EB',
      'accent-light': '#1E3A8A',
      success: '#34D399',
      warning: '#FBBF24',
      danger: '#F87171',
      'formula-bg': '#451A03',
    },
  },
  spacing: {
    xs: '4px',
    sm: '8px',
    md: '16px',
    lg: '24px',
    xl: '32px',
    '2xl': '48px',
  },
  radius: {
    sm: '6px',
    md: '8px',
    lg: '12px',
    xl: '16px',
  },
  shadows: {
    sm: '0 1px 2px rgba(0,0,0,0.05)',
    md: '0 4px 6px -1px rgba(0,0,0,0.1)',
    lg: '0 10px 15px -3px rgba(0,0,0,0.1)',
    float: '0 20px 25px -5px rgba(0,0,0,0.1), 0 8px 10px -6px rgba(0,0,0,0.1)',
  },
  transitions: {
    fast: '150ms ease-out',
    normal: '200ms ease-out',
    slow: '300ms cubic-bezier(0.4, 0, 0.2, 1)',
  },
  breakpoints: {
    mobile: '768px',
    tablet: '1024px',
    desktop: '1280px',
  },
  typography: {
    'page-title': { size: '24px', weight: 600, 'line-height': 1.3 },
    'section-title': { size: '18px', weight: 600, 'line-height': 1.4 },
    body: { size: '14px', weight: 400, 'line-height': 1.6 },
    document: { size: '16px', weight: 400, 'line-height': 1.75 },
    caption: { size: '12px', weight: 500, 'line-height': 1.4 },
    mono: { size: '14px', weight: 400, 'line-height': 1.6 },
  },
  sidebar: {
    collapsed: '64px',
    expanded: '240px',
  },
  header: {
    height: '56px',
  },
  statusbar: {
    height: '32px',
  },
} as const

export type Theme = 'light' | 'dark'

export function getColors(theme: Theme = 'light') {
  return tokens.colors[theme]
}

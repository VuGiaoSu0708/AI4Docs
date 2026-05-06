# Component Design Specifications

## Buttons

### Variants
| Variant | Background | Text | Border | Hover |
|---------|-----------|------|--------|-------|
| Primary | accent | white | none | accent-hover |
| Secondary | surface-hover | text-primary | border | border-darker |
| Ghost | transparent | text-secondary | none | surface-hover |
| Danger | danger | white | none | danger-darker |
| Icon | transparent | text-secondary | border | surface-hover |

### Sizes
| Size | Height | Padding | Font |
|------|--------|---------|------|
| sm | 32px | 8px 12px | 12px |
| md | 40px | 12px 16px | 14px |
| lg | 48px | 16px 24px | 16px |

## Cards

### Base Card
```
background: surface
border: 1px solid border
border-radius: lg (12px)
padding: md (16px)
box-shadow: sm
transition: box-shadow 200ms, transform 200ms

hover:
  box-shadow: md
  transform: translateY(-1px)
```

### Stats Card
- Large number (32px, bold)
- Label (12px, muted)
- Optional trend indicator
- Accent color top border (4px)

### Task Card
- Status indicator (left border, 4px)
- Title + status badge
- Progress bar
- Metadata row
- Action buttons (right)

## Progress Bars

### Linear
- Height: 8px
- Border radius: full
- Background: surface-hover
- Fill: accent (with transition)
- Optional: striped animation when running

### Circular
- Size: 32px, 48px, 64px
- Stroke width: 3px
- Color: accent
- Background track: surface-hover

## Badges

### Status Badges
| Status | Background | Text | Icon |
|--------|-----------|------|------|
| Pending | gray-100 | gray-600 | ⏳ |
| Running | blue-100 | blue-600 | 🔄 |
| Completed | green-100 | green-600 | ✅ |
| Failed | red-100 | red-600 | ❌ |

## Floating Toolbar

### Design
- Background: rgba(255, 255, 255, 0.9)
- Backdrop filter: blur(12px)
- Border: 1px solid border
- Border radius: md (8px)
- Box shadow: lg
- Padding: sm (8px)

### Position
- Appears above selected text
- 8px gap from selection
- Centered horizontally on selection

### Animation
- Enter: scale(0.9) opacity(0) → scale(1) opacity(1), 150ms
- Exit: opacity(1) → opacity(0), 100ms

## Glassmorphism Panel

### Design
- Background: rgba(255, 255, 255, 0.8)
- Backdrop filter: blur(16px)
- Border: 1px solid rgba(255, 255, 255, 0.2)
- Border radius: lg (12px)
- Box shadow: float

## Document Section Card

### Design
- Border left: 3px solid (color based on section type)
- Padding: md
- Margin bottom: sm

### Section Type Colors
| Type | Border Color | Background |
|------|-------------|------------|
| Text | transparent | surface |
| Heading | accent | accent-light |
| Table | warning | warning-light |
| Formula | warning | formula-bg |
| Image | success | success-light |

## Sidebar

### Collapsed
- Width: 64px
- Icons only, centered
- Hover: tooltip with label

### Expanded
- Width: 240px
- Icons + labels
- Project list section

### Animation
- Width transition: 300ms, cubic-bezier(0.4, 0, 0.2, 1)
- Label fade: opacity 0 → 1, 200ms, delay 100ms
- Content resize: flex-basis transition

## Header

### Height: 56px
- Background: surface
- Border bottom: 1px solid border
- Box shadow: sm
- Z-index: 50

### Layout
- Left: Sidebar toggle + Breadcrumb
- Center: Page title (optional)
- Right: Actions + Settings

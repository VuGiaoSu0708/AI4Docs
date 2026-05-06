# Animation Specifications

## Global Transitions

### Page Enter
```
Initial: opacity: 0, translateY: 8px
Animate: opacity: 1, translateY: 0
Duration: 200ms
Easing: ease-out
```

### Page Exit
```
Initial: opacity: 1, translateY: 0
Animate: opacity: 0, translateY: -8px
Duration: 150ms
Easing: ease-in
```

## Component Animations

### Button Hover
```
Property: transform, box-shadow
From: scale(1), shadow-sm
To: scale(1.02), shadow-md
Duration: 150ms
Easing: ease-out
```

### Card Hover
```
Property: transform, box-shadow
From: translateY(0), shadow-sm
To: translateY(-2px), shadow-md
Duration: 200ms
Easing: ease-out
```

### Panel Slide-In (Right)
```
Property: translateX
From: 100%
To: 0%
Duration: 300ms
Easing: cubic-bezier(0.4, 0, 0.2, 1)
```

### Panel Slide-In (Left)
```
Property: translateX
From: -100%
To: 0%
Duration: 300ms
Easing: cubic-bezier(0.4, 0, 0.2, 1)
```

### Sidebar Toggle
```
Property: width
Collapsed: 64px
Expanded: 240px
Duration: 300ms
Easing: cubic-bezier(0.4, 0, 0.2, 1)

Labels:
  Property: opacity
  From: 0
  To: 1
  Delay: 100ms
  Duration: 200ms
```

### Floating Toolbar
```
Enter:
  Property: scale, opacity
  From: scale(0.9), opacity(0)
  To: scale(1), opacity(1)
  Duration: 150ms
  Easing: ease-out

Exit:
  Property: opacity
  From: opacity(1)
  To: opacity(0)
  Duration: 100ms
```

### Progress Bar
```
Property: width
Duration: 300ms
Easing: ease-in-out
```

### Toast Notification
```
Enter:
  Property: translateY, opacity
  From: translateY(20px), opacity(0)
  To: translateY(0), opacity(1)
  Duration: 200ms

Exit:
  Property: translateX, opacity
  From: translateX(0), opacity(1)
  To: translateX(100%), opacity(0)
  Duration: 200ms
```

### Modal Overlay
```
Overlay:
  Property: opacity
  From: 0
  To: 1
  Duration: 200ms

Content:
  Property: scale, opacity
  From: scale(0.95), opacity(0)
  To: scale(1), opacity(1)
  Duration: 200ms
  Delay: 50ms
```

## Status Animations

### Running Indicator
```
Property: opacity
Keyframes:
  0%: opacity(1)
  50%: opacity(0.5)
  100%: opacity(1)
Duration: 1.5s
Iteration: infinite
Easing: ease-in-out
```

### Loading Spinner
```
Property: rotate
Keyframes:
  0%: rotate(0deg)
  100%: rotate(360deg)
Duration: 1s
Iteration: infinite
Easing: linear
```

### Success Checkmark
```
Property: stroke-dashoffset
From: full offset
To: 0
Duration: 300ms
Easing: ease-out
```

### Error Shake
```
Property: translateX
Keyframes:
  0%, 100%: translateX(0)
  25%: translateX(-5px)
  75%: translateX(5px)
Duration: 300ms
Easing: ease-in-out
```

## Scroll Animations

### Fade In On Scroll
```
Trigger: IntersectionObserver
Property: opacity, translateY
From: opacity(0), translateY(20px)
To: opacity(1), translateY(0)
Duration: 300ms
Easing: ease-out
```

## Reduced Motion

```css
@media (prefers-reduced-motion: reduce) {
  * {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl/Cmd + K` | Command palette |
| `Ctrl/Cmd + U` | Upload document |
| `Ctrl/Cmd + B` | Toggle sidebar |
| `Ctrl/Cmd + T` | Toggle translation view |
| `Esc` | Close panels, deselect |
| `?` | Show shortcuts |

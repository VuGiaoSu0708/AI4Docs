# Screen Design Specifications

## 1. Dashboard

### Layout
- Header with title and "New Project" button
- Stats row: 4 cards (Projects, Documents, Tasks, Storage)
- Two-column grid below
- Left: Recent Projects
- Right: Active Tasks

### Stats Cards
```
┌─────────────────┐
│ [Icon] Label    │
│                 │
│     12          │
│  ↑ 2 new        │
└─────────────────┘
```

### Recent Projects
- List of project cards
- Each: icon, name, doc count, size
- Hover: shadow + lift

### Active Tasks
- Task mini-cards
- Progress bar + status
- Click to go to full task queue

## 2. Project View

### Layout
- Header: back button, project name, upload button
- Filter bar: file type filter, sort, view toggle
- Grid/List toggle
- Document cards grid

### Document Card (Grid)
```
┌─────────────────┐
│                 │
│   [Thumbnail]   │
│                 │
├─────────────────┤
│ filename.pdf    │
│ ✅ Translated   │
│ 12 pages • 2MB  │
│ [Open] [⋯]      │
└─────────────────┘
```

### Document Row (List)
```
┌────────────────────────────────────────┐
│ [📄] filename.pdf │ 12p │ ✅ │ 2MB │ ⋯ │
└────────────────────────────────────────┘
```

## 3. Document Reader

### Header
- Back button
- Document name
- Layout toggle: [🖥️ Focus] [🖥️ Workspace]
- Translation button
- Settings dropdown

### Focus Mode
```
┌────────────────────────────────────┐
│                                    │
│        Document Content            │
│     (max-width: 800px, center)    │
│                                    │
│  View: [Original] [Translated]     │
│        [Bilingual ▼]               │
│                                    │
│  ─── Section Title ───            │
│                                    │
│  [Bilingual View]                  │
│                                    │
└────────────────────────────────────┘
```

### Workspace Mode
```
┌────────┬─────────────────┬────────┐
│        │                 │        │
│ Section│   Document      │ Agent  │
│  Nav   │   Content       │ Panel  │
│        │                 │        │
│        │                 │        │
│        │                 │        │
│        │                 │        │
└────────┴─────────────────┴────────┘
```

### Bilingual View Options

#### Side-by-Side (Default)
```
┌────────────────────┬────────────────────┐
│ Original Text      │ Translated Text    │
│                    │                    │
│ Paragraph 1...     │ [Vietnamese]       │
│                    │                    │
├────────────────────┼────────────────────┤
│ Paragraph 2...     │ [Vietnamese]       │
│                    │                    │
└────────────────────┴────────────────────┘
```

#### Stacked
```
┌─────────────────────────────────────┐
│ Original Text                       │
│ Paragraph 1...                      │
├─────────────────────────────────────┤
│ Translated Text                     │
│ [Vietnamese]                        │
└─────────────────────────────────────┘
```

#### Tabs
```
┌─────────────────────────────────────┐
│ [Original] [Translated] [Bilingual] │
├─────────────────────────────────────┤
│                                     │
│ Active tab content...               │
│                                     │
└─────────────────────────────────────┘
```

#### Interleaved
```
┌─────────────────────────────────────┐
│ Original: Paragraph 1...            │
│                                     │
│ Translated: [Vietnamese]            │
├─────────────────────────────────────┤
│ Original: Paragraph 2...            │
│                                     │
│ Translated: [Vietnamese]            │
└─────────────────────────────────────┘
```

## 4. Task Queue

### Layout
- Header with refresh button
- Task cards in list
- Each card expandable

### Task Card
```
┌────────────────────────────────────────┐
│ [🟢] Translating "book.pdf"     [⏸ ✕] │
│ ████████████░░░░░░░░░░░░░░░░░  45%    │
│ 156/320 pages • ~12 min • High Rank   │
└────────────────────────────────────────┘
```

### Expanded Card
```
┌────────────────────────────────────────┐
│ [🟢] Translating "book.pdf"     [⏸ ✕] │
│ ████████████░░░░░░░░░░░░░░░░░  45%    │
│                                        │
│ Details:                               │
│ • Started: 10:30 AM                    │
│ • Model: gemma4:31b-cloud              │
│ • Sections: 156 of 320 completed       │
│                                        │
│ [View Log] [Cancel]                    │
└────────────────────────────────────────┘
```

## 5. Crawler

### Layout
- Two tabs: [Import by URL] [Import by Title]
- URL input with advanced options
- JS hook editor (collapsible)
- Recent crawls list

### URL Import
```
┌────────────────────────────────────────┐
│ URL: [https://...                 ]   │
│                                        │
│ ⚙️ Advanced Options                   │
│ ┌──────────────────────────────────┐  │
│ │ 🪝 JS Hooks: [On/Off]            │  │
│ │ 🖼️ Screenshot Fallback: [On/Off]│  │
│ │ 🔄 Auto-translate: [On/Off]     │  │
│ └──────────────────────────────────┘  │
│                                        │
│        [🚀 Start Crawl]               │
└────────────────────────────────────────┘
```

## 6. Settings

### Layout
- Tabs: [LLM Models] [OCR] [Storage] [Appearance]

### LLM Models Tab
```
┌────────────────────────────────────────┐
│ 🥇 High Rank Tasks                     │
│ ┌──────────────────────────────────┐  │
│ │ gemma4:31b-cloud                 │  │
│ │ ● Online  [Test] [Edit] [Delete]│  │
│ │ Translation, Complex Analysis    │  │
│ └──────────────────────────────────┘  │
│                                        │
│ [+ Add Model]                          │
└────────────────────────────────────────┘
```

## 7. Storage Audit

### Layout
- Storage usage overview
- Breakdown charts
- Per-project usage
- Cleanup actions

### Storage Overview
```
┌────────────────────────────────────────┐
│ 📊 Storage Usage                       │
│ ┌────────────────────────────────────┐ │
│ │ ████████████████████░░░░ 68%       │ │
│ │ 2.4 GB / 10 GB used                │ │
│ └────────────────────────────────────┘ │
│                                        │
│ Breakdown:                             │
│ Documents  ████████████████  1.2 GB   │
│ Crawls     ██████████░░░░░░  600 MB   │
│ Exports    █████░░░░░░░░░░░  300 MB   │
│ Temp       ███░░░░░░░░░░░░░  180 MB   │
│ Orphaned   █░░░░░░░░░░░░░░░  120 MB   │
└────────────────────────────────────────┘
```

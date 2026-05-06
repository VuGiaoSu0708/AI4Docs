# Crawler Integration Architecture

## Overview
Crawl4AI is integrated as a self-hosted Docker service. The backend communicates with it via HTTP API for crawling, and via JS hooks for advanced extraction.

## Crawl4AI Configuration
- Base URL: `http://crawl4ai:11235` (Docker internal)
- Default config: headless=True, markdown output, screenshot fallback
- Proxy escalation enabled for anti-bot
- Session persistence for multi-page crawls

## JS Hooks for Encrypted Content
Crawl4AI supports hooks at 8 pipeline stages. For encrypted/obfuscated content (common in light novels):

### Hook Strategy 1: DOM Interception
```javascript
// Hook executed after page load, before extraction
// Targets common obfuscation: canvas text, custom fonts, encrypted text nodes
async function on_page_context_created(page, context) {
  // Inject script to intercept decryption functions
  await page.add_init_script(() => {
    // Monitor common decryption patterns
    const originalTextContent = Object.getOwnPropertyDescriptor(Node.prototype, 'textContent');
    Object.defineProperty(Node.prototype, 'textContent', {
      get() { return originalTextContent.get.call(this); },
      set(value) {
        window.__decryptedTexts = window.__decryptedTexts || [];
        window.__decryptedTexts.push(value);
        originalTextContent.set.call(this, value);
      }
    });
  });
}
```

### Hook Strategy 2: Screenshot + OCR Fallback
If JS hooks fail to extract text:
1. Crawl4AI captures full-page screenshot
2. Backend receives screenshot image
3. RapidOCR extracts text
4. EasyOCR fallback if confidence low
5. Text stored as document sections

### Hook Strategy 3: Network Interception
```javascript
async function before_goto(page, context, url) {
  await page.route('**/*', (route) => {
    // Intercept API calls that return decrypted content
    if (route.request().url().includes('/api/content')) {
      route.continue().then(async (response) => {
        const body = await response.body();
        // Store decrypted payload
      });
    } else {
      route.continue();
    }
  });
}
```

## Title-to-URL Resolution
When user provides only a title (e.g., light novel name):
1. Use Crawl4AI to search Google / DuckDuckGo for title
2. LLM (Low rank) ranks search results by relevance
3. Select top URL
4. Proceed with crawl

## Anti-Bot Measures
- Crawl4AI automatic 3-tier detection
- Proxy escalation via ProxyConfig
- User-agent rotation
- Cookie jar persistence
- Request delay jitter

## Content Processing
After crawl:
1. Receive Markdown from Crawl4AI
2. Parse into sections (headings, paragraphs, tables)
3. Store as Document with sections
4. Optionally trigger translation
5. Generate embeddings

## Error Handling
- CAPTCHA detected → store screenshot, notify user
- Blocked → retry with proxy, then notify
- Timeout → retry with longer wait
- All failures logged in CrawlJob.error_message

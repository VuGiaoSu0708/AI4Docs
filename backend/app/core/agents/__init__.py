import json
from typing import Dict, Any


async def research_agent(selected_text: str, context: str, llm_client, crawler_client) -> Dict[str, Any]:
    """Research highlighted text on the web."""
    messages = [
        {"role": "system", "content": "You are a research assistant. Generate 3 concise web search queries based on the user's highlighted text."},
        {"role": "user", "content": f"Context: {context}\n\nHighlighted text: {selected_text}\n\nGenerate search queries."},
    ]
    queries_text = await llm_client.chat(messages, temperature=0.7)
    queries = [q.strip("- ") for q in queries_text.split("\n") if q.strip()][:3]

    sources = []
    for query in queries:
        try:
            search_url = f"https://duckduckgo.com/html/?q={query.replace(' ', '+')}"
            result = await crawler_client.crawl(search_url, screenshot=False)
            if result.get("markdown"):
                sources.append({
                    "url": search_url,
                    "title": f"Search: {query}",
                    "snippet": result["markdown"][:500],
                })
        except Exception:
            continue

    sources_text = "\n\n".join([f"Source {i+1}:\n{s['snippet']}" for i, s in enumerate(sources)])
    messages = [
        {"role": "system", "content": "You are a research assistant. Synthesize information from web sources to answer about the highlighted text."},
        {"role": "user", "content": f"Question: {selected_text}\n\nSources:\n{sources_text}\n\nProvide a concise, well-sourced answer."},
    ]
    answer = await llm_client.chat(messages, temperature=0.7)

    return {
        "result": answer,
        "sources": sources,
    }


async def summarize_agent(selected_text: str, context: str, llm_client) -> Dict[str, Any]:
    """Summarize text while preserving formulas."""
    messages = [
        {"role": "system", "content": "You are a summarization assistant. Summarize the text concisely. Do NOT summarize formulas or equations; preserve them exactly as-is. After the summary, add a section 'Formula Explanations' where you explain each formula's meaning."},
        {"role": "user", "content": f"Context: {context}\n\nText to summarize:\n{selected_text}"},
    ]
    result = await llm_client.chat(messages, temperature=0.5, max_tokens=2000)
    return {"result": result}


async def formula_agent(selected_text: str, latex: str, llm_client) -> Dict[str, Any]:
    """Explain a formula's variables and meaning."""
    messages = [
        {"role": "system", "content": "You are a math tutor. Explain the given formula in detail. Define each variable, explain the operation, and give an intuitive explanation."},
        {"role": "user", "content": f"Formula LaTeX: {latex}\n\nContext: {selected_text}\n\nExplain this formula."},
    ]
    result = await llm_client.chat(messages, temperature=0.5, max_tokens=1500)
    return {"result": result, "latex": latex}


async def ask_agent(selected_text: str, question: str, context: str, llm_client) -> Dict[str, Any]:
    """Answer a custom question about highlighted text."""
    messages = [
        {"role": "system", "content": "You are a helpful assistant. Answer the user's question based on the provided document context and highlighted text."},
        {"role": "user", "content": f"Document context: {context}\n\nHighlighted text: {selected_text}\n\nQuestion: {question}"},
    ]
    result = await llm_client.chat(messages, temperature=0.7, max_tokens=2000)
    return {"result": result}

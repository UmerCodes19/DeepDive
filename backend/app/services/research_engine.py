import asyncio
import time
import re
from typing import Callable, Dict, Any, List, Set
from app.config import settings
from app.services.search_service import search_service
from app.services.document_service import document_service
from app.services.llm_service import llm_service

async def run_research(question: str, depth: str, emit: Callable[[Dict[str, Any]], asyncio.Future]) -> None:
    start_time = time.time()
    budget = settings.depth_search_budgets.get(depth, 8)
    searches_used = 0

    # 1. PLAN
    try:
        plan = await llm_service.plan(question)
    except Exception as e:
        await emit({"type": "error", "message": f"Planning failed: {str(e)}"})
        return

    await emit({"type": "plan", "sub_questions": plan.sub_questions})

    findings = []          # accumulated (fact, source_id)
    sources = {}           # source_id -> full source metadata
    read_source_ids = set() # source IDs that we actually read successfully
    source_counter = 1

    # Keep sub_questions as a list we can insert into if a gap is found
    sub_questions_list = list(plan.sub_questions)

    step_index = 1
    # Loop over sub-questions, dynamically queueing follow-ups if needed, bounded by budget
    while step_index <= len(sub_questions_list):
        if searches_used >= budget:
            break

        sub_q = sub_questions_list[step_index - 1]

        # Build search query
        try:
            query = await llm_service.build_search_query(sub_q, findings)
        except Exception as e:
            await emit({"type": "error", "message": f"Query builder failed: {str(e)}"})
            return

        # Emit search starts for both pools
        await emit({
            "type": "search_start",
            "step_index": step_index,
            "sub_question": sub_q,
            "query": query,
            "source_pool": "papers"
        })
        await emit({
            "type": "search_start",
            "step_index": step_index,
            "sub_question": sub_q,
            "query": query,
            "source_pool": "web"
        })

        # Run both clients in parallel
        try:
            raw_results = await search_service.search(query)
            searches_used += 1
        except Exception as e:
            await emit({"type": "error", "message": f"Search failed: {str(e)}"})
            return

        # Register and partition new sources
        new_sources = []
        for r in raw_results:
            url = r["url"]
            # Check if URL already registered
            existing_id = None
            for sid, src in sources.items():
                if src["url"] == url:
                    existing_id = sid
                    break
            
            if existing_id:
                continue

            sid = f"s{source_counter}"
            source_counter += 1
            src_data = {
                "id": sid,
                "url": url,
                "title": r["title"],
                "snippet": r["snippet"],
                "source_type": r["source_type"],
                "authors": r.get("authors", []),
                "published": r.get("published"),
                "venue": r.get("venue", "")
            }
            sources[sid] = src_data
            new_sources.append(src_data)

            # Emit citation registration
            await emit({
                "type": "citation_registered",
                "id": sid,
                "url": url,
                "title": r["title"],
                "domain": r.get("venue", "")
            })

        await emit({
            "type": "search_result",
            "step_index": step_index,
            "sources": new_sources
        })

        # Fetch and extract facts for top N sources
        sources_to_read = new_sources[:settings.top_n_sources_to_read]
        for src in sources_to_read:
            content = await document_service.fetch_and_extract(src["url"])
            
            if content.startswith("[Error]"):
                # Log fetch error but don't halt loop
                print(f"[WARN] Fetch failed for source {src['id']}: {content}")
                continue

            try:
                facts = await llm_service.extract_facts(sub_q, content)
            except Exception as e:
                print(f"[WARN] Fact extraction failed for source {src['id']}: {e}")
                continue

            read_source_ids.add(src["id"])
            findings.extend([{"fact": f, "source_id": src["id"]} for f in facts])
            
            await emit({
                "type": "source_read",
                "step_index": step_index,
                "source_id": src["id"],
                "facts": facts
            })

            # Standalone single-source summary
            try:
                summary = await llm_service.summarize_single_source(src, content, facts)
                await emit({
                    "type": "source_summary",
                    "source_id": src["id"],
                    "summary": summary.text,
                    "key_points": summary.key_points
                })
            except Exception as e:
                print(f"[WARN] Summary generation failed for source {src['id']}: {e}")

        # GAP CHECK
        try:
            gap = await llm_service.check_gap(sub_q, findings)
            await emit({
                "type": "gap_check",
                "step_index": step_index,
                "verdict": gap.verdict,
                "note": gap.note
            })

            # Queue follow-up if a gap was found and we still have budget
            if gap.verdict == "gap_found" and searches_used < budget and gap.follow_up_question:
                # Insert the follow-up question right after the current index
                sub_questions_list.insert(step_index, gap.follow_up_question)
        except Exception as e:
            print(f"[WARN] Gap check failed: {e}")

        step_index += 1

    # 2. CONFLICT DETECTION
    try:
        conflicts = await llm_service.find_conflicts(findings)
        for c in conflicts:
            # Double check that conflict references valid read sources
            if c["source_a"] in read_source_ids and c["source_b"] in read_source_ids:
                await emit({
                    "type": "conflict_noted",
                    "claim": c["claim"],
                    "source_a": c["source_a"],
                    "source_b": c["source_b"],
                    "note": c["note"]
                })
    except Exception as e:
        print(f"[WARN] Conflict detection failed: {e}")
        conflicts = []

    # 3. SYNTHESIZE REPORT
    # Filter findings to only those from successfully read sources
    valid_findings = [f for f in findings if f["source_id"] in read_source_ids]

    try:
        async for chunk in llm_service.synthesize_report_streaming(question, valid_findings, conflicts, depth):
            text = chunk.get("text", "")
            section = chunk.get("section", "Introduction")

            # Guardrail: Strip invalid citations and enforce they only point to read sources
            sanitized_text, citations = sanitize_citations(text, read_source_ids)
            
            # If the LLM generates a claim without a citation (and doesn't mark it as inference),
            # the prompt guidelines instruct the LLM to mark it as [Inference].
            # Here we just emit the sanitized text with valid citation IDs.
            await emit({
                "type": "report_chunk",
                "section": section,
                "text": sanitized_text,
                "citation_ids": citations
            })
    except Exception as e:
        await emit({"type": "error", "message": f"Synthesis failed: {str(e)}"})
        return

    elapsed_ms = int((time.time() - start_time) * 1000)
    await emit({
        "type": "done",
        "search_count": searches_used,
        "duration_ms": elapsed_ms
    })

def sanitize_citations(text: str, read_source_ids: Set[str]) -> tuple[str, List[str]]:
    """
    Regex filter to strip citations referring to sources we didn't read,
    returning the sanitized text and list of valid citations.
    """
    citations_found = []

    def replace_citation(match):
        c_group = match.group(1)  # e.g., "s1, s2"
        parts = [c.strip() for c in c_group.split(",")]
        valid_parts = [p for p in parts if p in read_source_ids]
        citations_found.extend(valid_parts)
        if not valid_parts:
            return ""  # remove invalid citation markers entirely
        return f"[{', '.join(valid_parts)}]"

    sanitized_text = re.sub(r"\[(s\d+(?:\s*,\s*s\d+)*)\]", replace_citation, text)
    return sanitized_text, list(set(citations_found))

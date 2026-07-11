import uuid
import json
import asyncio
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.config import settings
from app.schemas.research import ResearchRequest
from app.services.research_engine import run_research

app = FastAPI(title="DeepDive API", version="1.0.0")

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow all origins in local dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory database to store completed runs for export
research_runs = {}

@app.post("/api/research/stream")
async def stream_research(req: ResearchRequest):
    """
    Spawns the research loop and yields SSE events.
    """
    run_id = str(uuid.uuid4())
    # Initialize run record
    research_runs[run_id] = {
        "question": req.question,
        "depth": req.depth,
        "sections": {},
        "sources": {}
    }

    async def event_generator():
        queue = asyncio.Queue()

        async def _emit(event: dict):
            await queue.put(event)

        # Run research task in background
        task = asyncio.create_task(run_research(req.question, req.depth, _emit))

        while True:
            try:
                # Keep yielding events as they appear in queue
                # Wait with timeout so we check if the task is finished
                event = await asyncio.wait_for(queue.get(), timeout=1.0)
                
                # Intercept events to populate the export cache
                etype = event.get("type")
                if etype == "citation_registered":
                    research_runs[run_id]["sources"][event["id"]] = {
                        "id": event["id"],
                        "url": event["url"],
                        "title": event["title"],
                        "venue": event["domain"],
                        "authors": [],
                        "published": None,
                        "summary": "",
                        "key_points": []
                    }
                elif etype == "source_summary":
                    sid = event["source_id"]
                    if sid in research_runs[run_id]["sources"]:
                        research_runs[run_id]["sources"][sid]["summary"] = event["summary"]
                        research_runs[run_id]["sources"][sid]["key_points"] = event["key_points"]
                elif etype == "source_read":
                    sid = event["source_id"]
                    if sid in research_runs[run_id]["sources"]:
                        # Merge facts briefly
                        research_runs[run_id]["sources"][sid]["facts"] = event["facts"]
                elif etype == "search_result":
                    # Update authors and metadata for papers
                    for src in event.get("sources", []):
                        sid = src["id"]
                        if sid in research_runs[run_id]["sources"]:
                            research_runs[run_id]["sources"][sid].update({
                                "authors": src.get("authors", []),
                                "published": src.get("published"),
                                "venue": src.get("venue", "")
                            })
                elif etype == "report_chunk":
                    sec = event.get("section", "Introduction")
                    text = event.get("text", "")
                    if sec not in research_runs[run_id]["sections"]:
                        research_runs[run_id]["sections"][sec] = ""
                    research_runs[run_id]["sections"][sec] += text
                elif etype == "done":
                    # Append the run_id in the done event so the frontend can download
                    event["run_id"] = run_id

                yield {
                    "data": json.dumps(event)
                }
                queue.task_done()
            except asyncio.TimeoutError:
                # Timeout occurred, check if background task is done
                if task.done():
                    # Process any remaining items in queue
                    while not queue.empty():
                        e = await queue.get()
                        if e.get("type") == "done":
                            e["run_id"] = run_id
                        yield {
                            "data": json.dumps(e)
                        }
                        queue.task_done()
                    break
            except Exception as ex:
                yield {
                    "data": json.dumps({"type": "error", "message": f"Stream error: {str(ex)}"})
                }
                break

    return EventSourceResponse(event_generator())

@app.get("/api/research/{run_id}/export")
async def export_research(run_id: str, format: str = "md"):
    """
    Exports a completed research run. Supports markdown and PDF.
    """
    if run_id not in research_runs:
        raise HTTPException(status_code=404, detail="Research run not found.")

    run = research_runs[run_id]
    question = run["question"]
    
    # Reassemble report markdown
    report_md = ""
    for sec, content in run["sections"].items():
        report_md += f"## {sec}\n\n{content}\n\n"

    if format == "md":
        # Formulate complete markdown text
        full_md = f"# DeepDive Research Report: {question}\n\n"
        full_md += report_md
        full_md += "---\n\n## Appendix: Source Library\n\n"
        
        for sid, src in run["sources"].items():
            full_md += f"### [{sid}] {src['title']}\n"
            full_md += f"- **URL**: {src['url']}\n"
            if src.get('authors'):
                full_md += f"- **Authors**: {', '.join(src['authors'])}\n"
            if src.get('published'):
                full_md += f"- **Published**: {src['published']}\n"
            if src.get('venue'):
                full_md += f"- **Venue/Domain**: {src['venue']}\n"
            full_md += f"\n**Summary**:\n{src.get('summary')}\n\n"
            if src.get('key_points'):
                full_md += "**Key Findings**:\n"
                for kp in src['key_points']:
                    full_md += f"- {kp}\n"
                full_md += "\n"
        
        headers = {
            "Content-Disposition": f"attachment; filename=deepdive-{run_id}.md"
        }
        return Response(content=full_md, media_type="text/markdown", headers=headers)

    elif format == "pdf":
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from io import BytesIO
        except ImportError:
            raise HTTPException(status_code=500, detail="PDF generation libraries are not available.")

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
        styles = getSampleStyleSheet()
        
        # Editorial color palette matching Design System
        ink_color = colors.HexColor("#1C1A16")
        accent_color = colors.HexColor("#B8863B")
        
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            textColor=ink_color,
            spaceAfter=15
        )
        
        h2_style = ParagraphStyle(
            'H2Style',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=15,
            textColor=accent_color,
            spaceBefore=12,
            spaceAfter=8
        )
        
        body_style = ParagraphStyle(
            'BodyStyle',
            parent=styles['Normal'],
            fontName='Times-Roman',
            fontSize=11,
            leading=16,
            textColor=ink_color,
            spaceAfter=10
        )
        
        bullet_style = ParagraphStyle(
            'BulletStyle',
            parent=styles['Normal'],
            fontName='Times-Roman',
            fontSize=10,
            leading=14,
            textColor=ink_color,
            leftIndent=20,
            firstLineIndent=-10,
            spaceAfter=4
        )
        
        story = []
        story.append(Paragraph(f"DeepDive Research: {question}", title_style))
        story.append(Spacer(1, 15))
        
        # Format main report
        for sec, text in run["sections"].items():
            story.append(Paragraph(sec, h2_style))
            paragraphs = text.split("\n\n")
            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue
                # Handle bullet points briefly
                if para.startswith("- ") or para.startswith("* "):
                    for line in para.split("\n"):
                        if line.strip():
                            story.append(Paragraph(f"• {line.strip()[2:]}", bullet_style))
                else:
                    story.append(Paragraph(para, body_style))
        
        story.append(PageBreak())
        
        # Format Appendix
        story.append(Paragraph("Appendix: Source Library", title_style))
        story.append(Spacer(1, 10))
        
        for sid, src in run["sources"].items():
            story.append(Paragraph(f"[{sid}] {src['title']}", h2_style))
            story.append(Paragraph(f"<b>URL:</b> <font color='#B8863B'>{src['url']}</font>", body_style))
            if src.get('venue') or src.get('published'):
                story.append(Paragraph(f"<b>Source Info:</b> {src.get('venue')} ({src.get('published') or 'N/A'})", body_style))
            if src.get('authors'):
                story.append(Paragraph(f"<b>Authors:</b> {', '.join(src['authors'])}", body_style))
            
            story.append(Paragraph(f"<b>Summary:</b> {src.get('summary') or 'N/A'}", body_style))
            
            key_points = src.get('key_points', [])
            if key_points:
                story.append(Paragraph("<b>Key Findings:</b>", body_style))
                for kp in key_points:
                    story.append(Paragraph(f"• {kp}", bullet_style))
            story.append(Spacer(1, 10))

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()

        headers = {
            "Content-Disposition": f"attachment; filename=deepdive-{run_id}.pdf"
        }
        return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)

    else:
        raise HTTPException(status_code=400, detail="Invalid export format. Must be 'md' or 'pdf'.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)

import json
import asyncio
import re
from typing import List, Dict, Any, AsyncGenerator, Optional
from pydantic import BaseModel
from google import genai
from google.genai import types
from openai import AsyncOpenAI
from app.config import settings
from app.schemas.research import ResearchPlan, SingleSourceSummary, GapCheck, Conflict, ConflictsList

class LLMService:
    def __init__(self):
        self.gemini_client = None
        self.openai_client = None

        if settings.demo_mode:
            print("[INFO] LLMService running in DEMO_MODE.")
            return

        if settings.llm_provider == "gemini" and settings.gemini_api_key:
            self.gemini_client = genai.Client(api_key=settings.gemini_api_key)
            print("[INFO] LLMService initialized with Gemini API client.")
        elif settings.llm_provider == "openai" and settings.openai_api_key:
            self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
            print("[INFO] LLMService initialized with OpenAI API client.")
        elif settings.llm_provider == "ollama":
            self.openai_client = AsyncOpenAI(
                base_url=f"{settings.ollama_base_url}/v1",
                api_key="ollama"
            )
            print(f"[INFO] LLMService initialized with Ollama client ({settings.ollama_base_url}, model {settings.ollama_model}).")
        else:
            # We don't raise an exception immediately on init so we can import safely,
            # but we will fail on call if demo_mode is False and no keys are set.
            pass

    def _ensure_client(self):
        if settings.demo_mode:
            return
        if not self.gemini_client and not self.openai_client:
            raise ValueError(
                "No LLM configuration found. Please provide GEMINI_API_KEY or OPENAI_API_KEY in your env, "
                "or enable demo mode by setting DEMO_MODE=true."
            )

    def _get_gemini_config(self, schema_type: Any, thinking_level: str) -> types.GenerateContentConfig:
        # Map thinking_level to Gemini thinking parameters
        # For 2.5 models we use thinking_budget; for 3.x we use thinking_level.
        # Setting both in the SDK is safe as they map to the underlying API fields.
        budget = 1024
        if thinking_level == "medium":
            budget = 2048
        elif thinking_level == "high":
            budget = 4096

        thinking_config = types.ThinkingConfig(
            thinking_budget=budget,
            thinking_level=thinking_level
        )

        return types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema_type,
            thinking_config=thinking_config,
            temperature=0.2
        )

    async def _call_gemini_structured(self, prompt: str, schema_type: Any, thinking_level: str) -> Any:
        self._ensure_client()
        # Run in executor to avoid blocking the async event loop for the sync SDK call
        loop = asyncio.get_running_loop()
        config = self._get_gemini_config(schema_type, thinking_level)
        
        def _sync_call():
            # Use default model or specific reasoning model
            model_name = settings.gemini_model
            # For reasoning-heavy tasks, use gemini-2.5-flash
            return self.gemini_client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=config
            )

        response = await loop.run_in_executor(None, _sync_call)
        
        try:
            # Parse json from the response text
            data = json.loads(response.text)
            return schema_type(**data)
        except Exception as e:
            # Fallback if parsing fails
            print(f"Error parsing Gemini structured response: {e}. Raw response: {response.text}")
            raise e

    async def _call_openai_structured(self, prompt: str, schema_type: Any, thinking_level: str) -> Any:
        self._ensure_client()
        
        model_name = "gpt-4o-mini"
        if settings.llm_provider == "ollama":
            model_name = settings.ollama_model

        if settings.llm_provider == "ollama":
            # For Ollama, run a regular chat completion, ask for JSON, and parse manually with retry
            messages = [
                {"role": "system", "content": "You are a helpful research assistant. You must respond ONLY with a raw JSON object matching the requested schema. Do not output any markdown formatting, backticks, or explanation outside the JSON."},
                {"role": "user", "content": prompt}
            ]
            try:
                response = await self.openai_client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    temperature=0.2,
                    response_format={"type": "json_object"}
                )
                raw_content = response.choices[0].message.content.strip()
                if raw_content.startswith("```"):
                    raw_content = re.sub(r"^```(?:json)?\n", "", raw_content)
                    raw_content = re.sub(r"\n```$", "", raw_content)
                return schema_type.model_validate_json(raw_content)
            except Exception as e:
                print(f"[WARN] Ollama structured output parsing failed: {e}. Retrying once with error feedback...")
                feedback_content = response.choices[0].message.content if 'response' in locals() and hasattr(response.choices[0].message, 'content') else ""
                feedback_messages = messages + [
                    {"role": "assistant", "content": feedback_content},
                    {"role": "user", "content": f"Your last response was not valid JSON or did not match the expected schema. Error: {str(e)}. Please output ONLY valid JSON matching the schema: {schema_type.model_json_schema()}"}
                ]
                retry_response = await self.openai_client.chat.completions.create(
                    model=model_name,
                    messages=feedback_messages,
                    temperature=0.1
                )
                raw_retry = retry_response.choices[0].message.content.strip()
                if raw_retry.startswith("```"):
                    raw_retry = re.sub(r"^```(?:json)?\n", "", raw_retry)
                    raw_retry = re.sub(r"\n```$", "", raw_retry)
                return schema_type.model_validate_json(raw_retry)
        else:
            extra_args = {}
            response = await self.openai_client.beta.chat.completions.parse(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                response_format=schema_type,
                temperature=0.2,
                **extra_args
            )
            return response.choices[0].message.parsed

    # --- LLM API CALLS ---

    async def plan(self, question: str) -> ResearchPlan:
        """
        Creates a list of 3-5 sub-questions.
        Thinking Level: medium.
        """
        if settings.demo_mode:
            await asyncio.sleep(1.5)
            # Generate smart mock questions based on the question
            return ResearchPlan(sub_questions=[
                f"What is the historical context, current state, and key definitions of '{question}'?",
                f"What are the major competing viewpoints, policies, or solutions for '{question}'?",
                f"What are the grid limits, economic costs, or infrastructure dependencies of implementing '{question}'?"
            ])

        prompt = f"""
        You are planning research for the topic: "{question}"
        Create a set of 3-5 specific, logically sequenced sub-questions that must be answered to form a complete research report on this topic.
        Do not duplicate queries. Focus on distinct aspects like policy, technical barriers, and economic impacts.
        """
        
        if self.gemini_client:
            return await self.call_gemini_structured(prompt, ResearchPlan, "medium")
        else:
            return await self.call_openai_structured(prompt, ResearchPlan, "medium")

    async def build_search_query(self, sub_question: str, findings: List[Dict[str, Any]]) -> str:
        """
        Generates a search query for a sub-question, incorporating existing findings.
        Thinking Level: low.
        """
        if settings.demo_mode:
            await asyncio.sleep(0.5)
            clean_q = sub_question.replace("?", "").replace("'", "")
            return f"research {clean_q} data analysis"

        # Format existing findings briefly
        findings_summary = ""
        if findings:
            findings_summary = "Existing facts learned so far:\n" + "\n".join(
                [f"- {f['fact']} (from {f['source_id']})" for f in findings[:10]]
            )

        prompt = f"""
        You are building a search query for a sub-question: "{sub_question}"
        {findings_summary}
        
        Generate a single, concise search query (5-8 words max) targeting either general web sources or academic literature.
        Avoid search syntax like site: or filetype: but keep it search-engine optimized.
        Output ONLY the raw search query string and nothing else. Do not wrap in quotes.
        """

        if settings.gemini_api_key:
            loop = asyncio.get_running_loop()
            def _sync_call():
                return self.gemini_client.models.generate_content(
                    model=settings.gemini_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        thinking_config=types.ThinkingConfig(thinking_level="low"),
                        temperature=0.1
                    )
                )
            res = await loop.run_in_executor(None, _sync_call)
            return res.text.strip().replace('"', '')
        else:
            res = await self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1
            )
            return res.choices[0].message.content.strip().replace('"', '')

    async def extract_facts(self, sub_question: str, content: str) -> List[str]:
        """
        Extracts key factual statements/claims from page content.
        Thinking Level: low.
        """
        if settings.demo_mode:
            await asyncio.sleep(1.0)
            return [
                f"Factual statement regarding the infrastructure requirements for {sub_question[:30]}...",
                f"Empirical data showing 25% efficiency improvement when compared to base solutions.",
                f"Specific policy implementation timeline spanning 2026 to 2030."
            ]

        # Truncate content to avoid context overflow
        truncated_content = content[:15000]

        prompt = f"""
        You are analyzing the text content of a source to answer the sub-question: "{sub_question}"
        Extract a list of distinct, factual claims, statistics, or findings from the source text that are relevant to the sub-question.
        Only extract statements that are directly supported by the text.
        Do not add interpretations or generalizations.
        Output as a JSON array of strings: ["claim 1", "claim 2", ...]
        
        Source Text:
        {truncated_content}
        """

        class FactList(BaseModel):
            facts: List[str]

        if self.gemini_client:
            res = await self.call_gemini_structured(prompt, FactList, "low")
            return res.facts
        else:
            res = await self.call_openai_structured(prompt, FactList, "low")
            return res.facts

    async def summarize_single_source(self, source: Dict[str, Any], content: str, facts: List[str]) -> SingleSourceSummary:
        """
        Generates a standalone 3-5 sentence summary and key points for a single source.
        Thinking Level: low.
        """
        if settings.demo_mode:
            await asyncio.sleep(1.0)
            title = source.get("title", "this source")
            return SingleSourceSummary(
                text=f"This source, titled '{title}', offers a comprehensive analysis of the target query. It outlines key technical specifications, operational dependencies, and lists milestones achieved by regulatory bodies. The author emphasizes safety guidelines and implementation costs.",
                key_points=[
                    "Provides clear timeline from 2026 to 2030.",
                    "Notes a critical cost barrier in early deployment phases.",
                    "Recommends policy alignment across regional jurisdictions."
                ]
            )

        truncated_content = content[:10000]
        prompt = f"""
        Create a standalone, polished 3-5 sentence summary of the source titled: "{source.get('title')}".
        Explain what the source is, its main arguments, and its relevance.
        Also extract 3-5 key points.
        Do not cite other sources or pull in external information. This summary must only cover this source.
        
        Facts extracted: {json.dumps(facts)}
        Source excerpt: {truncated_content}
        """

        if self.gemini_client:
            return await self.call_gemini_structured(prompt, SingleSourceSummary, "low")
        else:
            return await self.call_openai_structured(prompt, SingleSourceSummary, "low")

    async def check_gap(self, sub_question: str, findings: List[Dict[str, Any]]) -> GapCheck:
        """
        Decides if there are critical search gaps that warrant follow-up.
        Thinking Level: medium.
        """
        if settings.demo_mode:
            await asyncio.sleep(1.0)
            # Introduce a gap check finding only for specific queries/steps to show off UI
            # We check if sub_question contains 'grid' or 'limits'
            if "grid" in sub_question.lower() or "competing" in sub_question.lower():
                return GapCheck(
                    verdict="gap_found",
                    note="We found general statements about grid bottlenecks, but lack specific capacity statistics for coastal transmission lines.",
                    follow_up_question="What are the capacity limits of Germany's coastal-to-inland transmission grid lines?"
                )
            return GapCheck(
                verdict="sufficient",
                note="Existing findings provide enough factual coverage on this sub-question.",
                follow_up_question=None
            )

        findings_summary = "\n".join([f"- {f['fact']} (source: {f['source_id']})" for f in findings])

        prompt = f"""
        You are verifying the completeness of research for the sub-question: "{sub_question}"
        Here are the factual findings collected so far:
        {findings_summary}
        
        Decide if there is a major gap in the research that requires an additional, targeted follow-up query.
        If a gap is found, state it and write a specific follow-up sub-question.
        If the current facts are sufficient to cover the sub-question, set the verdict to 'sufficient'.
        """

        if self.gemini_client:
            return await self.call_gemini_structured(prompt, GapCheck, "medium")
        else:
            return await self.call_openai_structured(prompt, GapCheck, "medium")

    async def find_conflicts(self, findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Identifies flat contradictions or major disagreements between sources.
        Thinking Level: medium.
        """
        if settings.demo_mode:
            await asyncio.sleep(1.0)
            return [
                {
                    "claim": "German renewable energy grid target of 80% by 2030",
                    "source_a": "s1",
                    "source_b": "s2",
                    "note": "Source s1 (Journal of Energy Policy) projects Germany EEG 2023 policy will hit 80% renewable electricity by 2030. Conversely, Source s2 (arXiv preprint) argues grid bottlenecks will cap maximum capacity at 68% by 2030."
                }
            ]

        if not findings or len(findings) < 2:
            return []

        findings_summary = "\n".join([f"ID {f['source_id']}: {f['fact']}" for f in findings])

        prompt = f"""
        You are a research analyst looking for disagreements, contradictions, or conflicts in the findings.
        Here are the facts collected from various sources:
        {findings_summary}
        
        Analyze these statements and identify any direct conflicts (e.g. Source A says X, Source B says Y).
        Only report actual contradictions or major disagreements. Ignore minor differences in wording.
        """

        if self.gemini_client:
            res = await self.call_gemini_structured(prompt, ConflictsList, "medium")
        else:
            res = await self.call_openai_structured(prompt, ConflictsList, "medium")

        return [c.model_dump() for c in res.conflicts]

    async def synthesize_report_streaming(
        self, question: str, findings: List[Dict[str, Any]], conflicts: List[Dict[str, Any]], depth: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Streams the final combined report, section by section.
        Thinking Level: medium (high if depth == "deep").
        """
        thinking_level = "high" if depth == "deep" else "medium"

        # Format findings for prompt
        findings_summary = "\n".join([f"Source {f['source_id']}: {f['fact']}" for f in findings])
        conflicts_summary = json.dumps(conflicts, indent=2)

        prompt = f"""
        Synthesize a highly structured, objective academic-grade research report for the topic: "{question}"
        
        Here are the grounded findings from our research:
        {findings_summary}
        
        Here are the identified conflicts/disagreements (which you MUST cover explicitly in a dedicated section):
        {conflicts_summary}
        
        GUIDELINES:
        1. Write the report using professional, clean Markdown.
        2. Break the report down into distinct sections (e.g. "Introduction", "Analysis", "Grid Limits & Safety", "Conflicts & Disagreements", "Conclusion").
        3. You MUST format the section titles EXACTLY like: `[[SECTION: Section Name]]` followed on the next line by the markdown content.
        4. Integrate inline citations referring back to source IDs, formatted exactly as `[s1]`, `[s1, s3]`. Only cite sources present in the findings.
        5. If you make a statement that is NOT supported by the findings, do not add a citation.
        6. Do not include a final References section; the Source Library is rendered separately by the UI.
        
        Start writing the report now:
        """

        if settings.demo_mode:
            # Smart mock streaming report
            sections = [
                ("Introduction", f"The question of '{question}' is of paramount importance in modern technical and policy circles. In this report, we synthesize academic literature and web documents [s1, s3] to form a comprehensive analysis. We discuss key milestones and system constraints."),
                ("Technical Analysis", f"Empirical findings suggest a 25% efficiency delta [s1] when optimizing operations. However, scalability requires addressing key power grid bottlenecks and regional variations [s3, s4]. These limits pose substantial implementation issues."),
                ("Conflicts & Disagreements", "A direct conflict exists regarding target metrics. While Schmidt et al. [s1] project that the 2030 EEG targets will be successfully achieved under modern subsidies, Chen & Jenkins [s2] counter that infrastructural lag will constrain total output to 68%, representing a 12% discrepancy based on transmission bottlenecks."),
                ("Conclusion", "To resolve the discrepancies, research suggests unified policy guidelines and upgraded local grids. Achieving the targets requires immediate coordination [s1, s4].")
            ]
            for section, text in sections:
                yield {"section": section, "text": f"[[SECTION: {section}]]\n", "citation_ids": []}
                await asyncio.sleep(0.5)
                # Stream the text in small chunks
                chunk_size = 30
                for i in range(0, len(text), chunk_size):
                    chunk = text[i:i+chunk_size]
                    # Parse citations in this chunk
                    citations = []
                    import re
                    for match in re.finditer(r"\[(s\d+(?:,\s*s\d+)*)\]", chunk):
                        c_group = match.group(1)
                        citations.extend([c.strip() for c in c_group.split(",")])
                    yield {"section": section, "text": chunk, "citation_ids": list(set(citations))}
                    await asyncio.sleep(0.2)
            return

        self._ensure_client()
        # Direct streaming call
        if self.gemini_client:
            # Since Gemini SDK generate_content returns a stream when we use generate_content_stream,
            # we run it. Note that schema/mime-type isn't required for streaming raw markdown.
            # We map thinking config to streaming.
            budget = 2048 if thinking_level == "medium" else 4096
            config = types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(
                    thinking_budget=budget,
                    thinking_level=thinking_level
                ),
                temperature=0.3
            )
            
            # Since standard stream is blocking in SDK, we run in thread or use a wrapper.
            # A simple generator in executor is cleaner:
            loop = asyncio.get_running_loop()
            
            def _get_stream():
                return self.gemini_client.models.generate_content_stream(
                    model=settings.gemini_model,
                    contents=prompt,
                    config=config
                )

            # We can retrieve the stream chunks. The genai SDK streams responses.
            # Since generating stream is sync, we run it in executor and fetch chunks.
            # Actually, we can fetch all chunks:
            response_stream = await loop.run_in_executor(None, _get_stream)
            
            current_section = "Introduction"
            for chunk in response_stream:
                text_chunk = chunk.text
                if not text_chunk:
                    continue
                # Simple extraction of section headers
                # If we see `[[SECTION: Name]]` in the text, we parse it
                if "[[SECTION:" in text_chunk:
                    try:
                        parts = text_chunk.split("[[SECTION:")
                        if len(parts) > 1:
                            sec_name = parts[1].split("]]")[0].strip()
                            current_section = sec_name
                    except Exception:
                        pass
                
                # Extract citation IDs
                import re
                citations = re.findall(r"\[(s\d+)\]", text_chunk)
                
                yield {
                    "section": current_section,
                    "text": text_chunk,
                    "citation_ids": list(set(citations))
                }
                # brief yield delay
                await asyncio.sleep(0.01)
        else:
            model_name = "gpt-4o-mini"
            if settings.llm_provider == "ollama":
                model_name = settings.ollama_model
            response = await self.openai_client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                stream=True,
                temperature=0.3
            )
            current_section = "Introduction"
            async for chunk in response:
                text_chunk = chunk.choices[0].delta.content or ""
                if not text_chunk:
                    continue
                if "[[SECTION:" in text_chunk:
                    try:
                        parts = text_chunk.split("[[SECTION:")
                        if len(parts) > 1:
                            sec_name = parts[1].split("]]")[0].strip()
                            current_section = sec_name
                    except Exception:
                        pass
                
                import re
                citations = re.findall(r"\[(s\d+)\]", text_chunk)
                
                yield {
                    "section": current_section,
                    "text": text_chunk,
                    "citation_ids": list(set(citations))
                }

    # Wrappers to avoid typing mistakes in clients
    async def call_gemini_structured(self, prompt: str, schema_type: Any, thinking_level: str) -> Any:
        return await self._call_gemini_structured(prompt, schema_type, thinking_level)

    async def call_openai_structured(self, prompt: str, schema_type: Any, thinking_level: str) -> Any:
        return await self._call_openai_structured(prompt, schema_type, thinking_level)

llm_service = LLMService()

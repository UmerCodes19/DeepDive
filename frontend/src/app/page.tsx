"use client";

import React, { useState, useEffect } from "react";
import LandingPage from "@/components/LandingPage";
import ThinkingTimeline from "@/components/ThinkingTimeline";
import ReportView from "@/components/ReportView";
import SourceLibrary, { Source } from "@/components/SourceLibrary";

export default function Home() {
  const [question, setQuestion] = useState("");
  const [isResearching, setIsResearching] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const [events, setEvents] = useState<any[]>([]);
  const [sections, setSections] = useState<{ [key: string]: string }>({});
  const [sources, setSources] = useState<{ [key: string]: Source }>({});
  const [highlightedSourceId, setHighlightedSourceId] = useState<string | null>(null);
  const [exportRunId, setExportRunId] = useState<string | null>(null);
  
  // Detect demo mode from local state or endpoint
  const [demoMode, setDemoMode] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Quick check on mount if DEMO_MODE environment variable or setting is active
  useEffect(() => {
    // Check if DEMO_MODE=true is configured in our environment
    // We default to false, but we'll try to check by pinging the backend if running,
    // or just let the backend decide. If the backend fails with missing credentials,
    // we instruct the user.
    // In our client, we can toggle/auto-detect by running a ping.
    const checkDemoMode = async () => {
      try {
        // A simple query to see if we can trigger
        // We will default to checking local storage or set it based on URL params
        const urlParams = new URLSearchParams(window.location.search);
        if (urlParams.get("demo") === "true") {
          setDemoMode(true);
        }
      } catch (e) {
        console.log("No demo check possible", e);
      }
    };
    checkDemoMode();
  }, []);

  const handleStartResearch = async (searchQuery: string, depth: "quick" | "standard" | "deep") => {
    setQuestion(searchQuery);
    setIsResearching(true);
    setIsDone(false);
    setEvents([]);
    setSections({});
    setSources({});
    setExportRunId(null);
    setErrorMessage(null);

    try {
      const response = await fetch("http://localhost:8000/api/research/stream", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: searchQuery,
          depth: depth,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server responded with status ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      if (!reader) {
        throw new Error("Failed to initialize stream reader.");
      }

      let buffer = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || ""; // store remaining split chunk

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith("data:")) {
            try {
              const rawJson = trimmed.substring(5).trim();
              const event = JSON.parse(rawJson);

              // Update Event Log
              setEvents((prev) => [...prev, event]);

              // Process specific event types
              switch (event.type) {
                case "citation_registered":
                  setSources((prev) => ({
                    ...prev,
                    [event.id]: {
                      id: event.id,
                      url: event.url,
                      title: event.title,
                      venue: event.domain || "Web Source",
                      source_type: "website", // default until search_result matches
                      authors: [],
                      published: null,
                      summary: "",
                      key_points: [],
                    },
                  }));
                  break;

                case "search_result":
                  // Update source types and details
                  setSources((prev) => {
                    const updated = { ...prev };
                    event.sources.forEach((src: any) => {
                      if (updated[src.id]) {
                        updated[src.id] = {
                          ...updated[src.id],
                          source_type: src.source_type,
                          authors: src.authors || [],
                          published: src.published,
                          venue: src.venue || updated[src.id].venue,
                        };
                      }
                    });
                    return updated;
                  });
                  break;

                case "source_summary":
                  setSources((prev) => {
                    if (prev[event.source_id]) {
                      return {
                        ...prev,
                        [event.source_id]: {
                          ...prev[event.source_id],
                          summary: event.summary,
                          key_points: event.key_points || [],
                        },
                      };
                    }
                    return prev;
                  });
                  break;

                case "report_chunk":
                  setSections((prev) => {
                    const currentText = prev[event.section] || "";
                    return {
                      ...prev,
                      [event.section]: currentText + event.text,
                    };
                  });
                  break;

                case "done":
                  setIsDone(true);
                  setIsResearching(false);
                  if (event.run_id) {
                    setExportRunId(event.run_id);
                  }
                  break;

                case "error":
                  setErrorMessage(event.message);
                  setIsResearching(false);
                  break;

                default:
                  break;
              }
            } catch (err) {
              console.error("Failed to parse SSE JSON:", err);
            }
          }
        }
      }
    } catch (error: any) {
      console.error("Research failed:", error);
      setErrorMessage(error.message || "An unexpected error occurred while processing research.");
      setIsResearching(false);
    }
  };

  const handleCitationClick = (id: string) => {
    // Scroll smoothly to source library card
    const element = document.getElementById(`source-${id}`);
    if (element) {
      element.scrollIntoView({ behavior: "smooth", block: "center" });
      
      // Trigger flash highlight animation
      setHighlightedSourceId(id);
      setTimeout(() => {
        setHighlightedSourceId(null);
      }, 2500); // Highlight for 2.5 seconds
    }
  };

  const resetSearch = () => {
    setQuestion("");
    setIsResearching(false);
    setIsDone(false);
    setEvents([]);
    setSections({});
    setSources({});
    setExportRunId(null);
    setErrorMessage(null);
  };

  return (
    <main className="flex-1 flex flex-col min-h-screen">
      {/* Editorial Header */}
      <header className="border-b border-dd-rule py-4 px-6 flex justify-between items-center bg-dd-bg-raised/85 backdrop-blur-md sticky top-0 z-50 transition-all duration-300">
        <div className="flex items-center gap-3 cursor-pointer" onClick={resetSearch}>
          <span className="font-serif text-lg font-extrabold tracking-tight text-dd-ink select-none">
            Deep<span className="text-dd-accent font-light">Dive</span>
          </span>
          {/* Small quiet italic note for demo indicator */}
          <button
            type="button"
            onClick={() => setDemoMode(!demoMode)}
            className="text-[10px] font-sans italic text-dd-ink-faint hover:text-dd-accent transition-colors cursor-pointer select-none"
          >
            {demoMode ? (
              <span className="text-dd-accent font-semibold animate-pulse">
                (mock demo mode active)
              </span>
            ) : (
              <span>(enable mock demo)</span>
            )}
          </button>
        </div>

        {/* Query Settle State: Plain text instead of pill container */}
        {question && (
          <div className="hidden md:flex items-center gap-2 animate-drift-fade max-w-xl truncate text-xs font-sans text-dd-ink-muted">
            <span className="text-dd-ink-faint font-medium">Topic:</span>
            <span className="font-semibold text-dd-ink truncate">
              {question}
            </span>
          </div>
        )}

        <div className="flex items-center gap-3">
          {/* New Search Link (Understated text link) */}
          {question && (
            <button
              onClick={resetSearch}
              className="text-[10px] font-sans font-bold uppercase tracking-widest text-dd-accent hover:text-dd-ink transition-colors flex items-center gap-1 cursor-pointer"
            >
              <svg className="w-3 h-3" fill="none" stroke="currentColor" strokeWidth="2.5" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M10 19l-7-7 7-7" />
              </svg>
              New Dive
            </button>
          )}
        </div>
      </header>

      {/* Main Layout Area */}
      {!question ? (
        <LandingPage onSubmit={handleStartResearch} demoMode={demoMode} />
      ) : (
        <div className="flex-1 flex flex-col md:flex-row h-[calc(100vh-61px)] relative">
          
          {/* Left panel: Timeline */}
          <ThinkingTimeline events={events} isDone={isDone} />

          {/* Right panel: Report & Source Library */}
          <div className="flex-1 overflow-y-auto p-6 md:p-10 flex flex-col bg-dd-bg-raised/20">
            <div className="max-w-3xl w-full mx-auto space-y-12">
              
              {/* Header Title (Grounded report style) */}
              <div className="text-left space-y-1 pb-4">
                <h1 className="text-2xl md:text-3xl font-serif text-dd-ink font-semibold tracking-tight">
                  {question}
                </h1>
              </div>

              {/* Error Box */}
              {errorMessage && (
                <div className="p-4 rounded-xl border border-dd-error/30 bg-red-50 text-left animate-drift-fade">
                  <div className="flex gap-2 text-dd-error text-xs font-sans font-semibold uppercase tracking-wider mb-1">
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                    </svg>
                    Research Halted
                  </div>
                  <p className="text-xs font-sans text-dd-ink-muted leading-relaxed">
                    {errorMessage}
                  </p>
                  <button
                    onClick={resetSearch}
                    className="mt-3 text-xs font-sans font-semibold text-dd-bg bg-dd-ink hover:bg-dd-ink-muted py-1.5 px-3 rounded cursor-pointer"
                  >
                    Try Another Topic
                  </button>
                </div>
              )}

              {/* Core Report Content */}
              {!errorMessage && (
                <>
                  <ReportView sections={sections} onCitationClick={handleCitationClick} exportRunId={exportRunId} />
                  <SourceLibrary sources={sources} highlightedId={highlightedSourceId} />
                </>
              )}

            </div>
          </div>
        </div>
      )}
    </main>
  );
}

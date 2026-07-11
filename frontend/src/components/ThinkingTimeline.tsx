"use client";

import React, { useEffect, useRef, useState } from "react";

interface TimelineEvent {
  type: string;
  step_index?: number;
  sub_question?: string;
  sub_questions?: string[];
  query?: string;
  source_pool?: "web" | "papers";
  sources?: any[];
  source_id?: string;
  facts?: string[];
  verdict?: "sufficient" | "gap_found";
  note?: string;
  claim?: string;
  source_a?: string;
  source_b?: string;
  duration_ms?: number;
  search_count?: number;
  message?: string;
}

interface ThinkingTimelineProps {
  events: TimelineEvent[];
  isDone: boolean;
}

export default function ThinkingTimeline({ events, isDone }: ThinkingTimelineProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [isCollapsed, setIsCollapsed] = useState(false);

  // Auto-collapse when done, but let the user toggle it
  useEffect(() => {
    if (isDone) {
      setIsCollapsed(true);
    }
  }, [isDone]);

  // Auto-scroll to the bottom of the timeline on new events
  useEffect(() => {
    const container = containerRef.current;
    if (container) {
      container.scrollTo({
        top: container.scrollHeight,
        behavior: "smooth",
      });
    }
  }, [events]);

  const formatEventText = (e: TimelineEvent) => {
    switch (e.type) {
      case "plan":
        return `Outlined a research agenda with ${e.sub_questions?.length || 0} topics.`;
      case "search_start":
        return e.source_pool === "papers"
          ? "Checking academic repositories."
          : "Checking general web publications.";
      case "search_result":
        const papers = e.sources?.filter((s) => s.source_type === "paper").length || 0;
        const sites = e.sources?.filter((s) => s.source_type === "website").length || 0;
        return `Gathered ${papers} papers and ${sites} web documents.`;
      case "source_read":
        return `Noted ${e.facts?.length || 0} key details in source [${e.source_id}].`;
      case "gap_check":
        if (e.verdict === "gap_found") {
          return `Noticed a coverage gap: ${e.note}`;
        }
        return `Verified current coverage. No gaps found.`;
      case "done":
        return `Finished gathering notes.`;
      case "error":
        return `Something went wrong: ${e.message}`;
      default:
        return "";
    }
  };

  const getPhase = (type: string, verdict?: string) => {
    if (type === "plan") return "Planning";
    if (type === "search_start" || type === "search_result" || type === "source_read") return "Gathering Sources";
    if (type === "gap_check") return "Checking Gaps";
    if (type === "conflict_noted") return "Resolving Disagreements";
    if (type === "done") return "Completed";
    return "Exploring";
  };

  // Skip rendering certain internal events on the timeline to reduce clutter
  const filteredEvents = events.filter(
    (e) => e.type !== "source_summary" && e.type !== "citation_registered"
  );

  if (isCollapsed) {
    return (
      <div className="w-16 border-r border-dd-rule bg-dd-bg/40 flex flex-col items-center py-6 gap-6 transition-all duration-300">
        <button
          onClick={() => setIsCollapsed(false)}
          title="Show notes"
          className="p-1.5 rounded hover:bg-dd-accent-soft text-dd-ink-muted hover:text-dd-accent transition-colors cursor-pointer"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" d="M13 5l7 7-7 7M5 5l7 7-7 7" />
          </svg>
        </button>
        <div className="flex-1 flex flex-col gap-4 overflow-y-auto w-full items-center">
          {filteredEvents.map((e, idx) => {
            const isGap = e.type === "gap_check" && e.verdict === "gap_found";
            return (
              <div
                key={idx}
                title={formatEventText(e)}
                className={`w-2.5 h-2.5 rounded-full transition-all ${
                  isGap
                    ? "bg-dd-accent animate-pulse"
                    : e.type === "conflict_noted"
                    ? "bg-dd-error"
                    : "bg-dd-ink-faint"
                }`}
              />
            );
          })}
        </div>
      </div>
    );
  }

  // Phase tracker for dynamic header groupings
  let lastPhase = "";

  return (
    <div className="w-full md:w-[32%] border-r border-dd-rule bg-dd-bg/10 flex flex-col h-full transition-all duration-300">
      {/* Quiet Header Margin style */}
      <div className="p-4 border-b border-dd-rule flex justify-between items-center bg-transparent">
        <div className="flex items-center gap-1.5">
          <span className="font-sans text-xs font-bold uppercase tracking-widest text-dd-ink-faint select-none">
            Notes
          </span>
        </div>
        {isDone && (
          <button
            onClick={() => setIsCollapsed(true)}
            className="text-[10px] font-sans font-bold uppercase tracking-widest text-dd-accent hover:text-dd-ink transition-colors cursor-pointer"
          >
            Hide notes
          </button>
        )}
      </div>

      {/* Log Body */}
      <div
        ref={containerRef}
        className="flex-1 overflow-y-auto p-6 space-y-5 scroll-smooth"
      >
        {filteredEvents.length === 0 ? (
          <div className="h-full flex items-center justify-center select-none">
            <span className="font-sans text-xs uppercase tracking-widest text-dd-ink-faint italic">
              Organizing...
            </span>
          </div>
        ) : (
          /* Single vertical rule timeline container */
          <div className="border-l border-dd-rule ml-3.5 pl-6 relative space-y-5 text-left">
            {filteredEvents.map((e, idx) => {
              const isGapFound = e.type === "gap_check" && e.verdict === "gap_found";
              const isConflict = e.type === "conflict_noted";
              const isSearchOrRead = e.type === "search_start" || e.type === "source_read";

              const currentPhase = getPhase(e.type, e.verdict);
              const showPhaseHeader = currentPhase !== lastPhase;
              lastPhase = currentPhase;

              // Unique Conflict Card (left hairline, italic text, no borders)
              const renderConflictItem = () => (
                <div
                  key={idx}
                  className="pl-4 border-l-2 border-l-dd-error bg-transparent text-left animate-drift-fade space-y-1.5 relative"
                >
                  <div className="absolute left-[-30px] top-1.5 w-1.5 h-1.5 rounded-full bg-dd-error" />
                  
                  <span className="text-[10px] font-sans font-bold uppercase tracking-wider text-dd-error block">
                    Disagreement Detected
                  </span>
                  <h3 className="text-xs font-serif font-semibold text-dd-ink">
                    {e.claim}
                  </h3>
                  <p className="text-[11px] font-sans text-dd-ink-muted leading-relaxed italic">
                    {e.note}
                  </p>
                  <div className="flex gap-2 text-[9px] font-sans text-dd-ink-faint uppercase tracking-wider">
                    <span>Source A: {e.source_a}</span>
                    <span>·</span>
                    <span>Source B: {e.source_b}</span>
                  </div>
                </div>
              );

              // Typographic formatting based on event types
              let textStyle = "text-xs font-sans text-dd-ink-muted leading-relaxed";
              if (isGapFound) {
                textStyle = "text-xs font-sans font-semibold text-dd-accent leading-relaxed";
              } else if (isSearchOrRead) {
                textStyle = "text-[10px] font-sans uppercase tracking-wider text-dd-ink-faint leading-relaxed";
              } else if (e.type === "done") {
                textStyle = "text-xs font-sans font-semibold text-dd-ink leading-relaxed";
              }

              // Marker on the rule (dot or serif step numbers)
              const renderMarker = () => {
                if (isGapFound) {
                  return <div className="absolute left-[-29px] top-1.5 w-2 h-2 rounded-full bg-dd-accent" />;
                }
                if (e.type === "done") {
                  return <div className="absolute left-[-29px] top-1.5 w-2 h-2 rounded-full bg-dd-ink" />;
                }
                if (e.step_index && (e.type === "search_result" || e.type === "gap_check")) {
                  return (
                    <span className="absolute left-[-31px] top-0 text-[10px] font-serif font-bold text-dd-ink-faint bg-[color:var(--dd-bg)] px-1 select-none">
                      {e.step_index}
                    </span>
                  );
                }
                return <div className="absolute left-[-28px] top-1.5 w-1.5 h-1.5 rounded-full bg-dd-rule" />;
              };

              return (
                <React.Fragment key={idx}>
                  {/* Dynamic Phase Running Header */}
                  {showPhaseHeader && (
                    <div className="pt-5 pb-1 border-b border-dd-rule/20 mb-2.5 animate-drift-fade select-none first:pt-0">
                      <span className="font-sans text-[11px] text-dd-accent font-bold uppercase tracking-wider inline-block">
                        {currentPhase}
                      </span>
                    </div>
                  )}

                  {isConflict ? (
                    renderConflictItem()
                  ) : (
                    <div
                      className="relative animate-drift-fade"
                      title={e.query ? `Raw query: ${e.query}` : undefined}
                    >
                      {renderMarker()}

                      <div className="space-y-1">
                        <p className={textStyle}>
                          {formatEventText(e)}
                        </p>

                        {/* Sub-questions in italic serif */}
                        {e.type === "plan" && e.sub_questions && (
                          <ol className="mt-2 pl-4 list-decimal text-xs font-serif italic text-dd-ink-muted space-y-1.5">
                            {e.sub_questions.map((sq, i) => (
                              <li key={i}>{sq}</li>
                            ))}
                          </ol>
                        )}

                        {/* Gap check subtext details */}
                        {isGapFound && e.note && (
                          <div className="mt-1 text-[11px] font-serif italic text-dd-ink-muted pl-2 border-l border-dd-rule/60">
                            Chasing gap: {e.note}
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </React.Fragment>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

"use client";

import React, { useState } from "react";

export interface Source {
  id: string;
  url: string;
  title: string;
  venue: string;
  source_type: "paper" | "website";
  authors?: string[];
  published?: string | null;
  summary?: string;
  key_points?: string[];
}

interface SourceLibraryProps {
  sources: { [key: string]: Source };
  highlightedId: string | null;
}

export default function SourceLibrary({ sources, highlightedId }: SourceLibraryProps) {
  const [expandedKeys, setExpandedKeys] = useState<{ [key: string]: boolean }>({});

  const toggleExpand = (id: string) => {
    setExpandedKeys((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  };

  const sourceList = Object.values(sources);

  if (sourceList.length === 0) {
    return null;
  }

  const renderCard = (src: Source) => {
    const isExpanded = !!expandedKeys[src.id];
    const isHighlighted = highlightedId === src.id;

    return (
      <div
        key={src.id}
        id={`source-${src.id}`}
        className={`py-8 border-b border-dd-rule/60 last:border-b-0 text-left transition-all duration-500 relative ${
          isHighlighted ? "bg-dd-accent-soft/30 pl-4 pr-2 border-l border-l-dd-accent" : ""
        }`}
      >
        <div className="flex justify-between items-start gap-4 mb-2">
          {/* Title as clean text link */}
          <h4 className="text-base font-serif font-bold text-dd-ink hover:text-dd-accent transition-colors">
            <a href={src.url} target="_blank" rel="noopener noreferrer" className="hover:underline">
              {src.title}
            </a>
          </h4>
          
          {/* Small Caps Text Badge - borderless */}
          <span
            className={`text-[9px] font-sans font-bold uppercase tracking-widest select-none shrink-0 ${
              src.source_type === "paper" ? "text-dd-accent" : "text-dd-ink-muted"
            }`}
          >
            {src.source_type === "paper" ? "Academic Paper" : "Web Source"}
          </span>
        </div>

        {/* Metadata in small regular font */}
        <div className="text-[11px] font-sans text-dd-ink-faint flex flex-wrap gap-x-4 gap-y-1 mb-3">
          {src.source_type === "paper" && src.authors && src.authors.length > 0 && (
            <div>
              <span className="font-semibold text-dd-ink-muted">Authors: </span>
              {src.authors.join(", ")}
            </div>
          )}
          {src.published && (
            <div>
              <span className="font-semibold text-dd-ink-muted">Published: </span>
              {src.published}
            </div>
          )}
          {src.venue && (
            <div>
              <span className="font-semibold text-dd-ink-muted">
                {src.source_type === "paper" ? "Venue: " : "Domain: "}
              </span>
              {src.venue}
            </div>
          )}
        </div>

        {/* Summary & Findings */}
        <div className="space-y-3 max-w-2xl">
          {src.summary ? (
            <p className="text-[13px] font-sans text-dd-ink-muted leading-relaxed">
              {src.summary}
            </p>
          ) : (
            <div className="text-[11px] font-sans text-dd-ink-faint italic flex items-center gap-1.5 py-1 select-none">
              <svg className="w-3.5 h-3.5 animate-spin text-dd-accent" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
              Extracting facts and compiling summary...
            </div>
          )}

          {/* Expandable Key Findings */}
          {src.key_points && src.key_points.length > 0 && (
            <div className="pt-1">
              <button
                type="button"
                onClick={() => toggleExpand(src.id)}
                className="text-[10px] font-sans font-semibold uppercase tracking-widest text-dd-accent hover:text-dd-ink flex items-center gap-1 transition-colors cursor-pointer"
              >
                {isExpanded ? "Hide key findings" : "Show key findings"}
                <svg
                  className={`w-3 h-3 transform transition-transform duration-200 ${
                    isExpanded ? "rotate-180" : ""
                  }`}
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {isExpanded && (
                <ul className="mt-3 pl-4 list-disc space-y-1.5 text-xs font-sans text-dd-ink-muted leading-relaxed animate-drift-fade max-w-xl">
                  {src.key_points.map((pt, idx) => (
                    <li key={idx}>{pt}</li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="border-t border-dd-rule pt-10 mt-12 max-w-2xl mx-auto space-y-6">
      <div className="text-left">
        <h3 className="text-[10px] font-sans font-bold uppercase tracking-widest text-dd-ink-faint mb-1.5 select-none">
          Source Library
        </h3>
        <p className="text-xs font-sans text-dd-ink-faint leading-relaxed max-w-lg select-none">
          Polished independent summaries of every academic publication and website analyzed during this research session.
        </p>
      </div>

      <div className="flex flex-col">
        {sourceList.map(renderCard)}
      </div>
    </div>
  );
}

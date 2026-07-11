"use client";

import React from "react";

interface ReportViewProps {
  sections: { [key: string]: string };
  onCitationClick: (id: string) => void;
  exportRunId?: string | null;
}

export default function ReportView({ sections, onCitationClick, exportRunId }: ReportViewProps) {
  
  // Custom superscript citations
  const renderParagraphContent = (text: string, isFirstParagraphOfReport: boolean = false) => {
    let firstChar = "";
    let remainingText = text;

    // Apply drop cap on the very first character of the report
    if (isFirstParagraphOfReport && text.trim().length > 0) {
      const trimmed = text.trim();
      firstChar = trimmed[0];
      remainingText = trimmed.substring(1);
    }

    const parts = remainingText.split(/(\[s\d+(?:\s*,\s*s\d+)*\])/g);
    const contentNodes = parts.map((part, idx) => {
      const match = part.match(/^\[(s\d+(?:\s*,\s*s\d+)*)\]$/);
      if (match) {
        const ids = match[1].split(",").map(id => id.trim());
        return (
          <sup key={idx} className="text-dd-accent font-sans font-extrabold hover:underline cursor-pointer select-none mx-0.5">
            {ids.map((id, subIdx) => (
              <span key={subIdx} onClick={() => onCitationClick(id)} className="px-0.5">
                {id.replace("s", "")}
                {subIdx < ids.length - 1 ? "," : ""}
              </span>
            ))}
          </sup>
        );
      }

      if (part.includes("[Inference]")) {
        const subParts = part.split("[Inference]");
        return (
          <React.Fragment key={idx}>
            {subParts[0]}
            <span className="px-1 py-0.5 border border-dashed border-dd-accent/40 text-dd-ink-muted text-[10px] font-sans font-medium rounded select-none mx-1 inline-flex items-center gap-0.5">
              Inference
            </span>
            {subParts[1]}
          </React.Fragment>
        );
      }

      return part;
    });

    if (firstChar) {
      return (
        <>
          <span className="float-left text-6xl font-serif font-bold text-dd-accent mr-3.5 mt-1.5 leading-none select-none">
            {firstChar}
          </span>
          {contentNodes}
        </>
      );
    }

    return contentNodes;
  };

  const renderSectionText = (text: string, isFirstSection: boolean) => {
    const lines = text.split("\n");
    let inList = false;
    let listItems: string[] = [];
    const elements: React.ReactNode[] = [];
    let paragraphCount = 0;

    const flushList = (key: number) => {
      if (listItems.length > 0) {
        elements.push(
          <ul key={`list-${key}`} className="list-disc pl-5 mb-4 space-y-1.5 text-dd-ink-muted font-sans text-xs leading-relaxed">
            {listItems.map((item, i) => (
              <li key={i}>{renderParagraphContent(item)}</li>
            ))}
          </ul>
        );
        listItems = [];
        inList = false;
      }
    };

    lines.forEach((line, index) => {
      const trimmed = line.trim();
      
      if (!trimmed) {
        flushList(index);
        return;
      }

      if (trimmed.startsWith("[[SECTION:")) {
        flushList(index);
        return;
      }

      if (trimmed.startsWith("### ")) {
        flushList(index);
        elements.push(
          <h4 key={index} className="text-sm font-sans font-bold text-dd-ink mt-5 mb-2.5">
            {trimmed.replace("### ", "")}
          </h4>
        );
      } else if (trimmed.startsWith("## ")) {
        flushList(index);
        elements.push(
          <h3 key={index} className="text-base font-serif font-bold text-dd-accent pb-1 border-b border-dd-rule mt-6 mb-3">
            {trimmed.replace("## ", "")}
          </h3>
        );
      } else if (trimmed.startsWith("# ")) {
        flushList(index);
        elements.push(
          <h2 key={index} className="text-lg font-serif font-semibold text-dd-ink mt-6 mb-3">
            {trimmed.replace("# ", "")}
          </h2>
        );
      } else if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
        inList = true;
        listItems.push(trimmed.substring(2));
      } else {
        flushList(index);
        paragraphCount++;
        const isFirstPara = isFirstSection && paragraphCount === 1;
        elements.push(
          <p 
            key={index} 
            className="font-serif text-dd-ink/90 mb-5 tracking-wide text-justify"
            style={{ fontSize: "var(--dd-font-body)", lineHeight: "var(--dd-font-body-line)" }}
          >
            {renderParagraphContent(trimmed, isFirstPara)}
          </p>
        );
      }
    });

    flushList(lines.length);
    return elements;
  };

  const sectionKeys = Object.keys(sections);

  return (
    <div className="max-w-2xl mx-auto relative space-y-10 pr-2">
      {/* Small Understated Right-Aligned Export Links */}
      {exportRunId && (
        <div className="absolute right-0 top-[-44px] flex gap-3 text-[10px] font-sans font-semibold uppercase tracking-widest text-dd-ink-faint animate-drift-fade">
          <a
            href={`http://localhost:8000/api/research/${exportRunId}/export?format=md`}
            download
            className="hover:text-dd-accent transition-colors flex items-center gap-1"
          >
            Markdown
          </a>
          <span className="text-dd-rule select-none">|</span>
          <a
            href={`http://localhost:8000/api/research/${exportRunId}/export?format=pdf`}
            download
            className="hover:text-dd-accent transition-colors flex items-center gap-1"
          >
            PDF
          </a>
        </div>
      )}

      {sectionKeys.length === 0 ? (
        <div className="h-48 flex items-center justify-center flex-col gap-2">
          <svg className="w-5 h-5 animate-spin text-dd-accent" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
          <span className="text-[11px] font-sans text-dd-ink-faint uppercase tracking-widest italic">
            Writing report...
          </span>
        </div>
      ) : (
        sectionKeys.map((secName, idx) => (
          <React.Fragment key={idx}>
            {/* Section Divider Ornament (Classic print device for section breaks) */}
            {idx > 0 && (
              <div className="flex items-center justify-center gap-4 py-6 select-none animate-drift-fade">
                <div className="w-8 h-px bg-dd-rule/60" />
                <span className="text-[10px] text-dd-accent font-serif font-light">✦</span>
                <div className="w-8 h-px bg-dd-rule/60" />
              </div>
            )}
            
            <div className="animate-drift-fade">
              <h2 className="text-lg md:text-xl font-serif font-bold text-dd-ink tracking-tight mb-4 select-none">
                {secName}
              </h2>
              <div className="text-left font-serif">
                {renderSectionText(sections[secName], idx === 0)}
              </div>
            </div>
          </React.Fragment>
        ))
      )}
    </div>
  );
}

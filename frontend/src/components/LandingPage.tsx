"use client";

import React, { useState, useEffect, useRef } from "react";

interface LandingPageProps {
  onSubmit: (question: string, depth: "quick" | "standard" | "deep") => void;
  demoMode: boolean;
}

const HEADLINES = [
  "What are you trying to understand?",
  "What are you curious about?",
  "What should we dig into?",
  "What's on your mind?",
];

const EXAMPLES = [
  "Compare renewable energy policy in Germany vs Japan",
  "What caused the 2008 financial crisis?",
  "How does CRISPR-Cas9 gene editing correct genetic defects?",
];

const EXAMPLES_TILTS = ["rotate-[-0.3deg]", "rotate-[0.2deg]", "rotate-[-0.15deg]"];

export default function LandingPage({ onSubmit, demoMode }: LandingPageProps) {
  // Pick exactly one random headline on mount and leave it static
  const [headline] = useState(() => HEADLINES[Math.floor(Math.random() * HEADLINES.length)]);
  const [typedText, setTypedText] = useState("");
  const [inputValue, setInputValue] = useState("");
  const [isFocused, setIsFocused] = useState(false);
  const [depth, setDepth] = useState<"quick" | "standard" | "deep">("standard");
  
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [isFlashing, setIsFlashing] = useState(false);
  const flashTimeout = useRef<NodeJS.Timeout | null>(null);

  // Typewriter effect runs once for the chosen headline
  useEffect(() => {
    setTypedText("");
    let charIndex = 0;
    let timer: NodeJS.Timeout;

    const type = () => {
      if (charIndex <= headline.length) {
        setTypedText(headline.substring(0, charIndex));
        charIndex++;
        timer = setTimeout(type, 50 + Math.random() * 20); // natural typing feel
      }
    };

    type();

    return () => clearTimeout(timer);
  }, [headline]);

  // Auto-grow textarea height
  useEffect(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = `${Math.min(textarea.scrollHeight, 200)}px`;
    }
  }, [inputValue]);

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInputValue(e.target.value);
    
    // Trigger faint background pulse decay
    setIsFlashing(true);
    if (flashTimeout.current) clearTimeout(flashTimeout.current);
    flashTimeout.current = setTimeout(() => setIsFlashing(false), 300);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (inputValue.trim()) {
      onSubmit(inputValue.trim(), depth);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="flex-1 flex flex-col items-center justify-center p-6 max-w-3xl w-full mx-auto relative animate-drift-fade">
      <div className="w-full text-center space-y-12">
        
        {/* Debossed Typewriter Headline */}
        <div className="h-20 flex items-center justify-center">
          <h1 className="dd-headline font-serif tracking-tight select-none">
            {typedText}
            <span className="font-mono text-dd-accent animate-pulse ml-0.5 font-bold">|</span>
          </h1>
        </div>

        {/* The Search Form */}
        <form onSubmit={handleSubmit} className="space-y-6 text-left">
          
          {/* Deckled edge input well with keypress background pulse overlay */}
          <div className="dd-input-well w-full relative">
            
            {/* Keystroke decay flash overlay */}
            <div 
              className={`absolute inset-0 pointer-events-none transition-opacity duration-300 ${
                isFlashing ? "bg-dd-ink/[0.04] opacity-100" : "opacity-0"
              }`} 
            />

            <textarea
              ref={textareaRef}
              rows={1}
              value={inputValue}
              onChange={handleInputChange}
              onFocus={() => setIsFocused(true)}
              onBlur={() => setIsFocused(false)}
              onKeyDown={handleKeyDown}
              placeholder="Describe your research question in detail..."
              className="w-full font-serif text-dd-ink bg-transparent outline-none resize-none placeholder-dd-ink-faint pr-12 leading-relaxed border-b border-dd-rule pb-3.5 mb-3 relative z-10"
              style={{ fontSize: "var(--dd-font-body)" }}
            />
            
            <div className="flex justify-between items-center pt-1.5 relative z-10">
              {/* Depth Selection Toggle (sans Inter font) */}
              <div className="flex items-center gap-2 text-xs text-dd-ink-muted">
                <span className="font-sans text-xs font-semibold text-dd-ink-faint select-none inline-block mr-1">
                  Depth:
                </span>
                <div className="flex items-center gap-2.5 font-sans">
                  {(["quick", "standard", "deep"] as const).map((d, i) => (
                    <React.Fragment key={d}>
                      {i > 0 && <span className="text-dd-rule select-none font-light">·</span>}
                      <button
                        type="button"
                        onClick={() => setDepth(d)}
                        className={`transition-all capitalize cursor-pointer pb-0.5 tracking-wide ${
                          depth === d
                            ? "text-dd-ink font-semibold border-b border-dd-accent"
                            : "text-dd-ink-muted hover:text-dd-ink font-normal border-b border-transparent"
                        }`}
                        style={{ fontSize: "var(--dd-font-ui)" }}
                      >
                        {d}
                      </button>
                    </React.Fragment>
                  ))}
                </div>
                <span className="text-[10px] text-dd-ink-faint italic ml-1 select-none">
                  ({depth === "quick" ? "3" : depth === "standard" ? "8" : "15"} searches)
                </span>
              </div>
            </div>
          </div>

          {/* Centered isolated Dive Button with 8px horizontal offset to break symmetry */}
          <div className="flex justify-center mt-8 translate-x-[8px]">
            <button
              type="submit"
              disabled={!inputValue.trim()}
              className="dd-dive-button flex items-center"
            >
              <span>Dive in</span>
              <svg
                width="14"
                height="14"
                viewBox="0 0 16 16"
                fill="none"
                xmlns="http://www.w3.org/2005/svg"
                className="ml-2.5 inline"
              >
                <path
                  d="M3 8H13M13 8L9 4M13 8L9 12"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </button>
          </div>

          {/* Example Links - Magazine "Further Reading" style, offset by 12px and tilted asymmetrically */}
          <div className="space-y-3 text-left max-w-xl pl-12 md:pl-16 pt-6 select-none">
            <span className="font-sans text-xs font-bold uppercase tracking-widest text-dd-ink-faint block select-none">
              Example paths to explore
            </span>
            <div className="flex flex-col gap-2.5">
              {EXAMPLES.map((ex, idx) => (
                <button
                  key={ex}
                  type="button"
                  onClick={() => {
                    setInputValue(ex);
                    if (textareaRef.current) {
                      textareaRef.current.focus();
                    }
                  }}
                  className={`font-serif italic text-dd-ink-muted hover:text-dd-accent transition-colors text-left flex items-start gap-2 cursor-pointer group ${
                    EXAMPLES_TILTS[idx % EXAMPLES_TILTS.length]
                  }`}
                  style={{ fontSize: "var(--dd-font-ui)" }}
                >
                  <span className="text-dd-accent font-sans not-italic transition-transform group-hover:translate-x-0.5">→</span>
                  <span className="hover:underline">{ex}</span>
                </button>
              ))}
            </div>
          </div>

        </form>
      </div>
    </div>
  );
}

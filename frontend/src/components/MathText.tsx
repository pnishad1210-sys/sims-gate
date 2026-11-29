"use client";

import React, { useMemo } from "react";
import katex from "katex";

interface MathTextProps {
  content?: string;
  className?: string;
  as?: "span" | "div" | "p";
}

export function MathText({ content = "", className = "", as = "span" }: MathTextProps) {
  const renderedHtml = useMemo(() => {
    if (!content) return "";

    // Regex to detect $$block math$$ or $inline math$
    const parts = content.split(/(\$\$[\s\S]*?\$\$|\$[^\$]+?\$)/g);

    return parts
      .map((part) => {
        if (!part) return "";
        if (part.startsWith("$$") && part.endsWith("$$")) {
          const math = part.slice(2, -2).trim();
          try {
            return katex.renderToString(math, { displayMode: true, throwOnError: false });
          } catch {
            return part;
          }
        } else if (part.startsWith("$") && part.endsWith("$")) {
          const math = part.slice(1, -1).trim();
          try {
            return katex.renderToString(math, { displayMode: false, throwOnError: false });
          } catch {
            return part;
          }
        } else {
          // Plain text - convert newlines to <br /> if any, and escape basic HTML tags
          return part
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
        }
      })
      .join("");
  }, [content]);

  const Component = as;
  return (
    <Component
      className={className}
      dangerouslySetInnerHTML={{ __html: renderedHtml }}
    />
  );
}

export default MathText;

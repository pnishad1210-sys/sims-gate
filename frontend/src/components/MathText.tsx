"use client";

import React, { useMemo } from "react";
import katex from "katex";

interface MathTextProps {
  content?: string;
  className?: string;
  as?: "span" | "div" | "p";
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function renderInlineMathAndMarkup(text: string): string {
  if (!text) return "";
  const mathTokens: string[] = [];

  const tokenized = text.replace(/(\$\$[\s\S]*?\$\$|\$[^\$]+?\$)/g, (part) => {
    const idx = mathTokens.length;
    let rendered = "";
    if (part.startsWith("$$") && part.endsWith("$$")) {
      const math = part.slice(2, -2).trim();
      try {
        rendered = `<span class="block my-2 overflow-x-auto">${katex.renderToString(math, {
          displayMode: true,
          throwOnError: false,
        })}</span>`;
      } catch {
        rendered = escapeHtml(part);
      }
    } else {
      const math = part.slice(1, -1).trim();
      try {
        rendered = katex.renderToString(math, { displayMode: false, throwOnError: false });
      } catch {
        rendered = escapeHtml(part);
      }
    }
    mathTokens.push(rendered);
    return `\uE000KMATH_${idx}\uE001`;
  });

  let esc = escapeHtml(tokenized);
  esc = esc.replace(/\*\*\*([^*\n]+?)\*\*\*/g, "<strong><em>$1</em></strong>");
  esc = esc.replace(/\*\*([^*\n]+?)\*\*/g, "<strong>$1</strong>");
  esc = esc.replace(/\*([^*\n]+?)\*/g, "<em>$1</em>");
  esc = esc.replace(/`([^`\n]+?)`/g, '<code class="px-1 py-0.5 rounded bg-slate-100 font-semibold text-[0.9em]">$1</code>');
  esc = esc.replace(/\r\n|\r|\n/g, "<br />");

  mathTokens.forEach((htmlChunk, idx) => {
    esc = esc.replace(`\uE000KMATH_${idx}\uE001`, htmlChunk);
  });

  return esc;
}

/**
 * Formats text safely with KaTeX math rendering, bold/italic markers, preserved line breaks,
 * and structured 2-column HTML tables for pipe-delimited NTA List-I / List-II match questions.
 */
export function MathText({ content = "", className = "", as = "span" }: MathTextProps) {
  const renderedHtml = useMemo(() => {
    if (!content) return "";

    const lines = content.replace(/\r\n|\r/g, "\n").split("\n");
    const tableLines = lines.filter((ln) => ln.includes(" | "));

    // Render structured List-I / List-II match table when 3+ pipe-delimited rows exist
    if (tableLines.length >= 3) {
      const before: string[] = [];
      const rows: string[][] = [];
      const after: string[] = [];
      let inTable = false;
      let tableDone = false;

      for (const ln of lines) {
        if (ln.includes(" | ") && !tableDone) {
          inTable = true;
          const sepIdx = ln.indexOf(" | ");
          rows.push([ln.slice(0, sepIdx).trim(), ln.slice(sepIdx + 3).trim()]);
        } else {
          if (inTable) tableDone = true;
          if (!tableDone) before.push(ln);
          else after.push(ln);
        }
      }

      const chunks: string[] = [];
      if (before.length > 0) {
        chunks.push(`<span class="block mb-2">${renderInlineMathAndMarkup(before.join("\n"))}</span>`);
      }

      let tableHtml = `<table class="w-full border-collapse my-2 text-xs sm:text-sm bg-white rounded-lg overflow-hidden border border-slate-300">`;
      rows.forEach((cols, idx) => {
        const left = renderInlineMathAndMarkup(cols[0] || "");
        const right = renderInlineMathAndMarkup(cols[1] || "");
        if (idx === 0 && /list/i.test(cols[0] || "")) {
          tableHtml += `<thead><tr class="bg-slate-100 text-slate-900 font-bold"><th class="border border-slate-300 px-3 py-1.5 text-left w-1/2">${left}</th><th class="border border-slate-300 px-3 py-1.5 text-left w-1/2">${right}</th></tr></thead><tbody>`;
        } else {
          if (idx === 0) tableHtml += `<tbody>`;
          tableHtml += `<tr><td class="border border-slate-200 px-3 py-1.5 align-top">${left}</td><td class="border border-slate-200 px-3 py-1.5 align-top">${right}</td></tr>`;
        }
      });
      tableHtml += `</tbody></table>`;
      chunks.push(tableHtml);

      if (after.length > 0) {
        chunks.push(`<span class="block mt-1.5">${renderInlineMathAndMarkup(after.join("\n"))}</span>`);
      }
      return chunks.join("");
    }

    return renderInlineMathAndMarkup(content);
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

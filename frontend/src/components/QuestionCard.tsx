import React, { useState } from "react";
import QuestionOption from "./QuestionOption";

type Option = { id?: number; label: string; text: string };

export default function QuestionCard({
  question,
  selected,
  onSelect,
  revealExplanation = false,
  bookmarked,
  onToggleBookmark,
  showExplanationToggle = true,
}: {
  question: any;
  selected?: string;
  onSelect: (label: string) => void;
  revealExplanation?: boolean;
  bookmarked?: boolean;
  onToggleBookmark?: () => void;
  showExplanationToggle?: boolean;
}) {
  const [showExplanation, setShowExplanation] = useState<boolean>(
    Boolean(revealExplanation),
  );
  const showing = Boolean(revealExplanation) || showExplanation;
  return (
    <div className="p-4 border rounded bg-white dark:bg-gray-800">
      <div className="mb-4 flex items-center justify-end text-sm text-gray-600 dark:text-gray-300">
        <div className="flex items-center gap-2">
          {typeof onToggleBookmark === "function" && (
            <button
              onClick={onToggleBookmark}
              className="px-2 py-1 border rounded text-sm"
              aria-pressed={Boolean((question as any).bookmarked)}
            >
              {question.bookmarked ? "★ Bookmarked" : "☆ Bookmark"}
            </button>
          )}
          {showExplanationToggle && question.explanation ? (
            <button
              onClick={() => setShowExplanation((s) => !s)}
              className="px-2 py-1 border rounded text-sm bg-gray-100 dark:bg-gray-700"
            >
              {showing ? "Hide explanation" : "Show explanation"}
            </button>
          ) : null}
        </div>
      </div>

      <div className="mb-4">
        <div className="font-medium">{question.question_text}</div>
      </div>

      <div className="space-y-3">
        {(question.options || []).map((opt: any) => {
          const label = opt.option_label ?? opt.label ?? "";
          const raw = opt.option_text ?? opt.text ?? "";
          const option: Option = { label, text: raw };
          const isSelected = selected === option.label;

          function cleanOptionText(text: string) {
            let t = text || "";
            try {
              // Helpers
              const escapeRegExp = (s: string) =>
                s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

              // If question has an explicit explanation, try removing any embedded portion first
              const expl = (question.explanation || "").trim();
              if (expl) {
                // If option contains a long prefix of the explanation, cut from that point
                const explPrefix = expl
                  .slice(0, Math.min(40, expl.length))
                  .toLowerCase();
                const idx = t.toLowerCase().indexOf(explPrefix);
                if (idx !== -1) {
                  t = t.slice(0, idx).trim();
                }
                // Remove exact occurrence if still present
                const reExpl = new RegExp(escapeRegExp(expl), "i");
                t = t.replace(reExpl, "").trim();
              }

              // Remove 'Choice "X" is correct/incorrect' and any trailing explanatory sentences
              t = t.replace(
                /\bChoice\s*["']?[A-Z]["']?\s*(is|was)?\s*(correct|incorrect)[\s\S]*/i,
                "",
              );

              // Remove common markers (Explanation, Answer, Correct, Reason) and anything after them
              t = t
                .split(
                  /\b(Explanation|EXPLANATION|Answer|Answer:|Correct|Correct:|Reason|Reason:)[\s:\-]?/i,
                )[0]
                .trim();
            } catch (e) {
              /* ignore */
            }
            return t;
          }

          const displayText = showing
            ? option.text
            : cleanOptionText(option.text);

          return (
            <QuestionOption
              key={option.label}
              label={option.label}
              text={displayText}
              selected={isSelected}
              onSelect={() => onSelect(option.label)}
            />
          );
        })}
      </div>
      {showing && question.explanation ? (
        <div className="mt-4 text-sm text-gray-600 dark:text-gray-300">
          <strong>Explanation:</strong> {question.explanation}
        </div>
      ) : null}
    </div>
  );
}

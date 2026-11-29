import React from "react";

export default function QuestionNavigator({
  questions,
  current,
  onJump,
}: {
  questions: Array<any>;
  current: number;
  answers?: Record<string, string>;
  visited?: Set<number>;
  bookmarkedIds?: Set<number>;
  onJump: (index: number) => void;
}) {
  return (
    <div className="grid grid-cols-5 gap-2">
      {questions.map((_, index) => {
        const selected = index === current;
        return (
          <button
            key={index}
            onClick={() => onJump(index)}
            className={`h-10 rounded-md border text-sm ${selected ? "bg-emerald-600 text-white" : "bg-white text-slate-700"}`}
          >
            {index + 1}
          </button>
        );
      })}
    </div>
  );
}

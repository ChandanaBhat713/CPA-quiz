import React from "react";

export default function QuestionOption({
  label,
  text,
  selected,
  onSelect,
}: {
  label: string;
  text: string;
  selected?: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      onClick={onSelect}
      role="button"
      aria-pressed={selected}
      className={`w-full text-left p-4 border rounded-md hover:shadow-sm transition ${selected ? "bg-emerald-600 text-white" : "bg-white dark:bg-gray-700"}`}
    >
      <div className="flex items-start gap-3">
        <div
          className={`w-8 h-8 rounded-full flex items-center justify-center font-semibold ${selected ? "bg-white text-emerald-600" : "bg-emerald-50 text-emerald-700"}`}
        >
          {label}
        </div>
        <div className="text-base">{text}</div>
      </div>
    </button>
  );
}

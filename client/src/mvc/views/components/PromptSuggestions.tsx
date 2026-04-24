type PromptSuggestionsProps = {
  prompts: string[];
  onSelect: (prompt: string) => void;
};

export const PromptSuggestions = ({ prompts, onSelect }: PromptSuggestionsProps) => {
  return (
    <div className="mt-8 grid w-full max-w-2xl gap-4 sm:grid-cols-2">
      {prompts.map((prompt) => (
         <button
           key={prompt}
           type="button"
           onClick={() => onSelect(prompt)}
          className="rounded-xl border border-slate-200 bg-white p-4 text-left text-sm font-medium text-slate-800 transition-all hover:border-indigo-500 dark:bg-white/5 dark:border-white/10 dark:text-slate-200"
         >
          {prompt}
        </button>
      ))}
    </div>
  );
};

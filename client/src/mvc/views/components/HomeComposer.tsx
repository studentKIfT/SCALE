import { PromptInput } from './chat/PromptInput';

type Model = {
  id: string;
  name: string;
};

type HomeComposerProps = {
  onSubmit: (prompt: string) => void;
  models?: Model[];
  selectedModel?: string;
  onSelectModel?: (modelId: string) => void;
  ollamaModels?: Model[];
  selectedOllamaModel?: string;
  onSelectOllamaModel?: (model: string) => void;
};

export const HomeComposer = ({
  onSubmit,
  models = [],
  selectedModel = '',
  onSelectModel,
  ollamaModels,
  selectedOllamaModel,
  onSelectOllamaModel,
}: HomeComposerProps) => {
  return (
    <div className="px-7 pb-7">
      <div className="rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-850)]/70 p-3 shadow-soft">
        <PromptInput
          placeholder="Describe the circuit you want to create..."
          onSubmit={onSubmit}
          models={models}
          selectedModel={selectedModel}
          onSelectModel={onSelectModel}
          ollamaModels={ollamaModels}
          selectedOllamaModel={selectedOllamaModel}
          onSelectOllamaModel={onSelectOllamaModel}
          autoFocus
        />
      </div>
      <p className="mt-2 text-center text-[11px] text-[var(--slate-600)]">
        SCALE can make mistakes. Verify generated circuits.
      </p>
    </div>
  );
};

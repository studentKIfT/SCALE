import { useEffect, useRef, useState } from 'react';
import type { FormEvent, KeyboardEvent } from 'react';

type Model = {
	id: string;
	name: string;
};

type PromptInputProps = {
	placeholder?: string;
	onSubmit: (prompt: string) => void;
	onStop?: () => void;
	isGenerating?: boolean;
	models?: Model[];
	selectedModel?: string;
	onSelectModel?: (model: string) => void;
	ollamaModels?: Model[];
	selectedOllamaModel?: string;
	onSelectOllamaModel?: (model: string) => void;
	autoFocus?: boolean;
};

const MAX_TEXTAREA_HEIGHT = 160;

export const PromptInput = ({
	placeholder,
	onSubmit,
	onStop,
	isGenerating = false,
	models,
	selectedModel,
	onSelectModel,
	ollamaModels,
	selectedOllamaModel,
	onSelectOllamaModel,
	autoFocus = false,
}: PromptInputProps) => {
	const [value, setValue] = useState('');
	const textareaRef = useRef<HTMLTextAreaElement | null>(null);

	useEffect(() => {
		const node = textareaRef.current;
		if (!node) {
			return;
		}

		node.style.height = 'auto';
		const nextHeight = Math.min(node.scrollHeight, MAX_TEXTAREA_HEIGHT);
		node.style.height = `${nextHeight}px`;
	}, [value]);

	useEffect(() => {
		if (autoFocus && textareaRef.current) {
			textareaRef.current.focus();
		}
	}, [autoFocus]);

	const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		if (isGenerating) {
			return;
		}
		if (!value.trim()) {
			return;
		}

		onSubmit(value);
		setValue('');
	};

	const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
		if (event.key === 'Enter' && !event.shiftKey) {
			event.preventDefault();
			if (isGenerating) {
				return;
			}
			if (value.trim()) {
				onSubmit(value);
				setValue('');
			}
		}
	};

	const handleContainerClick = () => {
		if (textareaRef.current) {
			textareaRef.current.focus();
		}
	};

	const showOllamaModelSelect =
		selectedModel === 'ollama' &&
		ollamaModels &&
		ollamaModels.length > 0 &&
		selectedOllamaModel !== undefined &&
		onSelectOllamaModel;

	const hasModelSelect = !!(models && selectedModel && onSelectModel);
	const hasSelects = showOllamaModelSelect || hasModelSelect;

	return (
		<form onSubmit={handleSubmit} className="flex items-end gap-3">
			<div
				onClick={handleContainerClick}
				className="relative flex flex-1 items-center rounded-xl border border-[var(--slate-700)] bg-[var(--slate-900)]/40 px-3 cursor-text"
			>
				<textarea
					ref={textareaRef}
					rows={1}
					value={value}
					onChange={(event) => setValue(event.target.value)}
					onKeyDown={handleKeyDown}
					placeholder={placeholder}
					className={`max-h-[160px] min-h-[40px] w-full resize-none bg-transparent py-2 text-sm leading-5 text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:outline-none${hasSelects ? ' pr-36' : ''}`}
				/>
				<div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-2">
					{showOllamaModelSelect ? (
						<select
							value={selectedOllamaModel}
							onChange={(event) => onSelectOllamaModel!(event.target.value)}
							onClick={(event) => event.stopPropagation()}
							className="h-8 rounded-full border border-[var(--violet-500)]/50 bg-[var(--slate-850)] px-3 text-xs font-semibold text-[var(--violet-300)]"
						>
							{ollamaModels!.map((model) => (
								<option key={model.id} value={model.id}>
									{model.name}
								</option>
							))}
						</select>
					) : null}
					{hasModelSelect ? (
						<select
							value={selectedModel}
							onChange={(event) => onSelectModel!(event.target.value)}
							onClick={(event) => event.stopPropagation()}
							className="h-8 rounded-full border border-[var(--slate-700)] bg-[var(--slate-850)] px-3 text-xs font-semibold text-[var(--slate-200)]"
						>
							{models!.map((model) => (
								<option key={model.id} value={model.id}>
									{model.name}
								</option>
							))}
						</select>
					) : null}
				</div>
			</div>
			{isGenerating ? (
				<button
					type="button"
					onClick={onStop}
					aria-label="Stop"
					className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--red-500)] text-sm font-semibold text-white hover:bg-[var(--red-600)]"
				>
					<svg aria-hidden="true" className="h-6 w-6" viewBox="0 0 24 24" fill="currentColor">
						<rect x="6" y="6" width="12" height="12" rx="2" />
					</svg>
				</button>
			) : (
				<button
					type="submit"
					aria-label="Send"
					className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[var(--violet-500)] to-[var(--violet-400)] text-sm font-semibold text-white"
				>
					<svg aria-hidden="true" className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
						<path d="M22 2L11 13" />
						<path d="M22 2L15 22l-4-9-9-4 20-7z" />
					</svg>
				</button>
			)}
		</form>
	);
};

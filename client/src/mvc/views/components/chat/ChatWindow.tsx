import type { ChatSession, ChatMessage } from '../../../models/workspace';
import { useState } from 'react';
import { MessageList } from './MessageList';
import { PromptInput } from './PromptInput';

type Model = {
	id: string;
	name: string;
};

type ErrorState = {
	type: string;
	message: string;
};

type ChatWindowProps = {
	chat: ChatSession;
	messages: ChatMessage[];
	onSend: (prompt: string, refinementInteractionId?: string) => void;
	models: Model[];
	selectedModel: string;
	onSelectModel: (model: string) => void;
	ollamaModels?: Model[];
	selectedOllamaModel?: string;
	onSelectOllamaModel?: (model: string) => void;
	errorMessage?: ErrorState | null;
	onRetry?: () => void;
	canRetry?: boolean;
	isGenerating?: boolean;
	onStop?: () => void;
	onLoadMore?: () => void;
	hasMore?: boolean;
	onImageOpen?: () => void;
	onImageClose?: () => void;
};

const formatChatTime = (dateStr: string): string => {
	const date = new Date(dateStr);
	const options: Intl.DateTimeFormatOptions = {
		year: 'numeric',
		month: 'short',
		day: 'numeric',
		hour: '2-digit',
		minute: '2-digit',
	};
	return date.toLocaleString(undefined, options);
};

const getSchematicTitle = (spiceText?: string): string | null => {
	if (!spiceText) return null;
	const lines = spiceText.split(/\r?\n/);
	for (const line of lines) {
		const trimmed = line.trim();
		if (trimmed.startsWith('*')) {
			const title = trimmed.replace(/^\*\s*/, '').trim();
			return title || 'Schematic';
		}
	}
	return null;
};

export const ChatWindow = ({
	chat,
	messages,
	onSend,
	models,
	selectedModel,
	onSelectModel,
	ollamaModels,
	selectedOllamaModel,
	onSelectOllamaModel,
	errorMessage,
	onRetry,
	canRetry = false,
	isGenerating = false,
	onStop,
	onLoadMore,
	hasMore = false,
	onImageOpen,
	onImageClose,
}: ChatWindowProps) => {
	const [selectedRefineMessage, setSelectedRefineMessage] = useState<ChatMessage | null>(null);

	const handleRefine = (message: ChatMessage) => {
		setSelectedRefineMessage(message);
	};

	const handleClearRefine = () => {
		setSelectedRefineMessage(null);
	};

	const handleSendWithRefine = (prompt: string) => {
		const refinementId = selectedRefineMessage?.interaction_id;
		onSend(prompt, refinementId);
		setSelectedRefineMessage(null);
	};

	return (
		<section className="flex min-h-0 flex-1 flex-col">
			<div className="border-b border-[var(--slate-800)] bg-[var(--slate-900)]/50 px-6 py-4">
				<h2 className="text-lg font-semibold text-[var(--slate-100)] line-clamp-3">{chat.title}</h2>
				<p className="text-xs text-[var(--slate-400)] mt-1">{formatChatTime(chat.created_at)}</p>
			</div>

			{errorMessage ? (
				<div className="px-6 pt-4">
					<div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-200">
						<div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
							<div>
								<span className="font-semibold">Error ({errorMessage.type}):</span> {errorMessage.message}
							</div>
							{onRetry ? (
								<button
									type="button"
									onClick={onRetry}
									disabled={!canRetry}
									className="rounded-lg border border-red-400/60 px-3 py-1.5 text-xs font-semibold text-red-200 transition hover:border-red-300 hover:text-red-100 disabled:cursor-not-allowed disabled:opacity-60"
								>
									Retry
								</button>
							) : null}
						</div>
					</div>
				</div>
			) : null}

			<div className="flex min-h-0 flex-1 flex-col">
				{hasMore && onLoadMore && (
					<div className="px-6 pt-4">
						<button
							type="button"
							onClick={onLoadMore}
							className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)]/70 px-4 py-2 text-sm font-semibold text-[var(--slate-300)] hover:bg-[var(--slate-800)] hover:border-[var(--violet-500)]/40"
						>
							Load earlier messages
						</button>
					</div>
				)}
				<MessageList messages={messages} onImageOpen={onImageOpen} onImageClose={onImageClose} onRefine={handleRefine} />
			</div>

			<div className="px-7 pb-7">
				{/* Refine quote */}
				{selectedRefineMessage && (
					<div className="mb-3 flex items-start gap-3 rounded-lg border-l-2 border-[var(--violet-500)] bg-[var(--slate-850)]/70 px-4 py-3">
						<div className="flex-1 min-w-0">
							<p className="text-xs font-semibold text-[var(--violet-400)] mb-1">Refining response</p>
							<p className="text-sm text-[var(--slate-300)] line-clamp-2">
								{getSchematicTitle(selectedRefineMessage.spice?.spice_text) || 'Schematic'}
							</p>
						</div>
						<button
							type="button"
							onClick={handleClearRefine}
							className="flex-shrink-0 text-[var(--slate-500)] hover:text-[var(--slate-300)] transition-colors"
							title="Cancel refine"
						>
							<svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
							</svg>
						</button>
					</div>
				)}
				<div className="rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-850)]/70 p-3 shadow-soft">
					<PromptInput
						placeholder="Add another circuit request..."
						onSubmit={selectedRefineMessage ? handleSendWithRefine : onSend}
						isGenerating={isGenerating}
						onStop={onStop}
						models={models}
						selectedModel={selectedModel}
						onSelectModel={onSelectModel}
						ollamaModels={ollamaModels}
						selectedOllamaModel={selectedOllamaModel}
						onSelectOllamaModel={onSelectOllamaModel}
					/>
				</div>
				<p className="mt-2 text-center text-[11px] text-[var(--slate-600)]">
					SCALE can make mistakes. Verify generated circuits.
				</p>
			</div>
		</section>
	);
};

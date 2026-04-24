import { useEffect, useRef, useState } from 'react';
import type { ChatMessage } from '../../../models/workspace';
import { ArtifactViewer } from '../../../../components/artifacts/ArtifactViewer';

type MessageListProps = {
  messages: ChatMessage[];
  onImageOpen?: () => void;
  onImageClose?: () => void;
  onRefine?: (message: ChatMessage) => void;
};

export const MessageList = ({ messages, onImageOpen, onImageClose, onRefine }: MessageListProps) => {
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const exportMenuRef = useRef<HTMLDivElement | null>(null);
  const [copiedMessageId, setCopiedMessageId] = useState<string | null>(null);
  const [scrollPosition, setScrollPosition] = useState<number>(0);
  const [openExportMessageId, setOpenExportMessageId] = useState<string | null>(null);

  const handleCopySpice = async (messageId: string, spiceText: string) => {
    try {
      await navigator.clipboard.writeText(spiceText);
      setCopiedMessageId(messageId);
      setTimeout(() => setCopiedMessageId(null), 1500);
    } catch (err) {
      console.error('Failed to copy SPICE code:', err);
    }
  };

  // Save scroll position before image opens
  const handleImageOpen = () => {
    if (scrollRef.current) {
      setScrollPosition(scrollRef.current.scrollTop);
    }
    if (onImageOpen) onImageOpen();
  };

  // Restore scroll position after image closes
  const handleImageClose = () => {
    if (onImageClose) onImageClose();
    setTimeout(() => {
      if (scrollRef.current) {
        scrollRef.current.scrollTop = scrollPosition;
      }
    }, 0);
  };

  useEffect(() => {
    // Auto-scroll to bottom when messages change
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages.length]);

  useEffect(() => {
    if (!openExportMessageId) return;

    const handleOutsideClick = (event: MouseEvent) => {
      if (!exportMenuRef.current) return;
      if (!exportMenuRef.current.contains(event.target as Node)) {
        setOpenExportMessageId(null);
      }
    };

    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, [openExportMessageId]);

  const parseMessageContent = (content: string) => {
    // Check if content contains markdown image syntax
    const imageRegex = /!\[([^\]]*)\]\(([^)]+)\)/g;
    const parts: (string | { type: 'image'; alt: string; src: string })[] = [];
    let lastIndex = 0;
    let match;

    while ((match = imageRegex.exec(content)) !== null) {
      // Add text before image
      if (match.index > lastIndex) {
        parts.push(content.substring(lastIndex, match.index));
      }
      // Add image
      parts.push({
        type: 'image',
        alt: match[1],
        src: match[2],
      });
      lastIndex = imageRegex.lastIndex;
    }

    // Add remaining text
    if (lastIndex < content.length) {
      parts.push(content.substring(lastIndex));
    }

    return parts.length > 0 ? parts : [content];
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

  const getArtifactLabel = (artifactType: string) => {
    if (artifactType === 'DOCUMENT') {
      return 'File';
    }
    return artifactType;
  };

  const triggerDownload = (url: string, filename: string) => {
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.rel = 'noopener';
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  return (
    <div
      ref={scrollRef}
      className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-6 py-6"
    >
      {messages.map((message, _messageIndex) => {
        const isUser = message.role === 'user';
        const isStopped = message.text === 'Generation stopped.';
        const schematicTitle = !isUser && message.spice
          ? getSchematicTitle(message.spice.spice_text)
          : null;
        const displayText = !isUser && message.spice
          ? (schematicTitle || 'Schematic')
          : message.text;
        const contentParts = parseMessageContent(displayText);
        const spiceCode = message.spice?.spice_text;
        const artifacts = message.artifacts || [];
        const schematicArtifact = artifacts.find(
          (artifact) => artifact.artifact_type === 'SCHEMATIC' && artifact.mime_type.startsWith('image/')
        );
        const downloadUrls = artifacts.reduce(
          (acc, artifact) => {
            if (artifact.mime_type === 'image/png') {
              acc.png = artifact.storage_uri;
            } else if (artifact.mime_type === 'image/svg+xml') {
              acc.svg = artifact.storage_uri;
            } else if (artifact.mime_type === 'application/pdf') {
              acc.pdf = artifact.storage_uri;
            }
            return acc;
          },
          {} as { png?: string; svg?: string; pdf?: string }
        );
        const hasExport = Boolean(downloadUrls.png || downloadUrls.svg || downloadUrls.pdf || schematicArtifact);
        const exportMenuOpen = openExportMessageId === message.message_id;

        return (
          <div key={message.message_id} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`max-w-[75%] rounded-2xl shadow-soft ${!isUser && !message.isPending ? 'animate-slide-in' : ''} ${
                isUser
                  ? 'bg-[var(--violet-500)] text-white overflow-hidden'
                  : 'bg-[var(--slate-850)] text-[var(--slate-200)]'
              }`}
            >
              {message.isPending ? (
                <div className="px-5 py-4">
                  <div className="flex items-center gap-3 text-sm text-[var(--slate-300)]">
                    <span className="chat-orbit-loader" aria-hidden="true" />
                    <span className="tracking-wide">Generating response</span>
                  </div>
                </div>
              ) : (
                <>
                  {/* Message text content */}
                  <div className={`px-4 py-3 space-y-2 text-sm leading-relaxed ${
                    isStopped ? 'text-red-300' : ''
                  }`}>
                    {contentParts.map((part, index) => {
                      if (typeof part === 'string') {
                        return <p key={index} className="whitespace-pre-wrap">{part}</p>;
                      } else if (part.type === 'image') {
                        return (
                          <ArtifactViewer
                            key={index}
                            imageUrl={part.src}
                            alt={part.alt}
                            spiceCode={spiceCode}
                            onImageOpen={handleImageOpen}
                            onImageClose={handleImageClose}
                          />
                        );
                      }
                      return null;
                    })}
                    
                    {/* Show artifacts (schematics, images) */}
                    {!isUser && schematicArtifact && (
                      <div className="mt-3">
                        <div className="rounded-lg overflow-hidden">
                          <ArtifactViewer
                            imageUrl={schematicArtifact.storage_uri}
                            alt="Circuit Schematic"
                            spiceCode={spiceCode}
                            downloadUrls={downloadUrls}
                            onImageOpen={handleImageOpen}
                            onImageClose={handleImageClose}
                            thumbnailClassName="bg-white p-2"
                            imageWrapperClassName="bg-white p-4"
                            imageClassName="bg-white"
                          />
                        </div>
                      </div>
                    )}
                  </div>
                  
                  {/* Show SPICE code if available */}
                  {!isUser && message.spice && (
                    <div className="px-4 pb-4">
                      <div className="text-xs font-semibold text-[var(--violet-400)] uppercase tracking-wide mb-2">
                        SPICE Code
                      </div>
                      <div 
                        className="relative rounded-xl bg-gradient-to-br from-[var(--slate-800)]/50 to-[var(--slate-900)]/70 border border-[var(--violet-500)]/40 transition-all duration-200"
                      >
                        <div className="relative">
                          <pre className="overflow-x-auto text-xs text-[var(--slate-300)] font-mono leading-relaxed bg-[var(--slate-950)]/50 p-4 pr-12 rounded-xl select-text">
                            <code>{message.spice.spice_text}</code>
                          </pre>
                          
                          {/* Copy button in top-right corner of code block */}
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleCopySpice(message.message_id, message.spice?.spice_text ?? '');
                            }}
                            className={`absolute top-3 right-3 flex items-center justify-center p-2 rounded-lg transition-all duration-200 backdrop-blur-sm ${
                              copiedMessageId === message.message_id 
                                ? 'text-green-400 bg-green-400/20 scale-110' 
                                : 'text-[var(--slate-400)] bg-[var(--slate-800)]/70 hover:text-[var(--violet-400)] hover:bg-[var(--slate-700)]/70'
                            }`}
                            title="Copy SPICE code"
                          >
                            {copiedMessageId === message.message_id ? (
                              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                              </svg>
                            ) : (
                              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                              </svg>
                            )}
                          </button>
                          
                          {/* Centered "Copied" overlay */}
                          {copiedMessageId === message.message_id && (
                            <div className="absolute inset-0 flex items-center justify-center bg-black/50 rounded-xl backdrop-blur-sm animate-fade">
                              <div className="bg-green-500 text-white px-6 py-3 rounded-full font-semibold text-sm shadow-lg shadow-green-500/50 animate-rise">
                                Copied!
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  )}
                  
                  {/* Show other artifacts as download links */}
                  {!isUser && artifacts.filter(a => a.artifact_type !== 'SCHEMATIC' || !a.mime_type.startsWith('image/')).filter(a => a.mime_type !== 'application/pdf').length > 0 && (
                    <div className="px-4 pb-4">
                      <div className="space-y-1">
                        {artifacts
                          .filter(a => a.artifact_type !== 'SCHEMATIC' || !a.mime_type.startsWith('image/'))
                          .filter(a => a.mime_type !== 'application/pdf')
                          .map(artifact => (
                            <a
                              key={artifact.artifact_id}
                              href={artifact.storage_uri}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="flex items-center gap-2 text-xs text-[var(--violet-400)] hover:text-[var(--violet-300)]"
                            >
                              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                              </svg>
                              {getArtifactLabel(artifact.artifact_type)}
                            </a>
                          ))}
                      </div>
                    </div>
                  )}
                </>
              )}
              {/* Refine button for assistant messages */}
              {!isUser && !message.isPending && !isStopped && onRefine && (
                <div className="flex items-center justify-between px-4 pb-3">
                  {hasExport ? (
                    <div className="relative" ref={exportMenuRef}>
                      <button
                        type="button"
                        onClick={() => setOpenExportMessageId(exportMenuOpen ? null : message.message_id)}
                        className="flex items-center gap-2 rounded-lg bg-[var(--slate-700)]/40 px-3 py-2 text-xs font-semibold text-[var(--slate-300)] hover:bg-[var(--slate-700)] hover:text-[var(--violet-400)] transition-colors"
                        title="Export in multiple formats"
                      >
                        <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
                          />
                        </svg>
                        Export
                      </button>
                      {exportMenuOpen && (
                        <div className="absolute bottom-full mb-2 left-0 bg-[var(--slate-950)] border border-[var(--slate-700)] rounded-lg shadow-xl overflow-hidden z-20">
                          <button
                            type="button"
                            onClick={() => {
                              const url = downloadUrls.png || schematicArtifact?.storage_uri;
                              if (url) {
                                triggerDownload(url, `circuit-schematic-${Date.now()}.png`);
                              }
                              setOpenExportMessageId(null);
                            }}
                            className="block w-full text-left px-4 py-2 text-[var(--slate-100)] text-xs hover:bg-[var(--slate-800)] transition-colors whitespace-nowrap"
                          >
                            PNG Image
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              if (downloadUrls.svg) {
                                triggerDownload(downloadUrls.svg, `circuit-schematic-${Date.now()}.svg`);
                              }
                              setOpenExportMessageId(null);
                            }}
                            className="block w-full text-left px-4 py-2 text-[var(--slate-100)] text-xs hover:bg-[var(--slate-800)] transition-colors whitespace-nowrap border-t border-[var(--slate-700)]"
                          >
                            SVG Vector
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              if (downloadUrls.pdf) {
                                triggerDownload(downloadUrls.pdf, `circuit-schematic-${Date.now()}.pdf`);
                              }
                              setOpenExportMessageId(null);
                            }}
                            className="block w-full text-left px-4 py-2 text-[var(--slate-100)] text-xs hover:bg-[var(--slate-800)] transition-colors whitespace-nowrap border-t border-[var(--slate-700)]"
                          >
                            PDF Document
                          </button>
                        </div>
                      )}
                    </div>
                  ) : (
                    <span />
                  )}
                  <button
                    type="button"
                    onClick={() => onRefine(message)}
                    className="flex items-center gap-2 rounded-lg bg-[var(--slate-700)]/40 px-3 py-2 text-xs font-semibold text-[var(--slate-300)] hover:bg-[var(--slate-700)] hover:text-[var(--violet-400)] transition-colors"
                    title="Refine response"
                  >
                    <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                    </svg>
                    Refine
                  </button>
                </div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
};

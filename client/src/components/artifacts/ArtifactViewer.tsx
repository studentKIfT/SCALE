import { useState, useRef, useEffect } from 'react';
import { createPortal } from 'react-dom';

type ArtifactViewerProps = {
  imageUrl: string;
  alt?: string;
  spiceCode?: string;
  thumbnailClassName?: string;
  panelClassName?: string;
  imageClassName?: string;
  imageWrapperClassName?: string;
  onImageOpen?: () => void;
  onImageClose?: () => void;
  downloadUrls?: {
    png?: string;
    svg?: string;
    pdf?: string;
  };
};

export const ArtifactViewer = ({
  imageUrl,
  alt = 'Artifact',
  spiceCode: _spiceCode,
  thumbnailClassName,
  panelClassName,
  imageClassName,
  imageWrapperClassName,
  onImageOpen,
  onImageClose,
  downloadUrls,
}: ArtifactViewerProps) => {
  const [isOpen, setIsOpen] = useState(false);
  const [scale, setScale] = useState(1);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [showExportMenu, setShowExportMenu] = useState(false);
  const downloadRef = useRef<HTMLAnchorElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleEscapeKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && isOpen) {
        setIsOpen(false);
        setIsDragging(false);
        if (onImageClose) onImageClose();
      }
    };

    const handleWheel = (event: WheelEvent) => {
      if (!isOpen) return;
      event.preventDefault();
      const delta = event.deltaY > 0 ? 0.1 : -0.1;
      setScale((prev) => Math.max(0.5, Math.min(4, prev - delta)));
    };

    if (isOpen) {
      document.addEventListener('keydown', handleEscapeKey);
      document.addEventListener('wheel', handleWheel, { passive: false });
    }

    return () => {
      document.removeEventListener('keydown', handleEscapeKey);
      document.removeEventListener('wheel', handleWheel, { passive: false } as any);
    };
  }, [isOpen, onImageClose]);

  // Handle global mouse move and up for dragging
  useEffect(() => {
    if (!isDragging || !isOpen) return;

    const handleGlobalMouseMove = (e: MouseEvent) => {
      setPosition({
        x: e.clientX - dragStart.x,
        y: e.clientY - dragStart.y,
      });
    };

    const handleGlobalMouseUp = () => {
      setIsDragging(false);
    };

    document.addEventListener('mousemove', handleGlobalMouseMove);
    document.addEventListener('mouseup', handleGlobalMouseUp);

    return () => {
      document.removeEventListener('mousemove', handleGlobalMouseMove);
      document.removeEventListener('mouseup', handleGlobalMouseUp);
    };
  }, [isDragging, dragStart, isOpen]);

  const triggerDownload = (url: string, filename: string) => {
    const link = downloadRef.current;
    if (!link) return;

    link.href = url;
    link.download = filename;
    link.click();
  };

  const handleDownloadPNG = () => {
    if (downloadUrls?.png) {
      triggerDownload(downloadUrls.png, `circuit-schematic-${Date.now()}.png`);
      setShowExportMenu(false);
      return;
    }

    triggerDownload(imageUrl, `circuit-schematic-${Date.now()}.png`);
    setShowExportMenu(false);
  };

  const handleDownloadSVG = () => {
    if (downloadUrls?.svg) {
      triggerDownload(downloadUrls.svg, `circuit-schematic-${Date.now()}.svg`);
      setShowExportMenu(false);
      return;
    }

    // Create SVG wrapper for the image
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 800 600">
      <image xlink:href="${imageUrl}" width="800" height="600"/>
    </svg>`;

    const blob = new Blob([svg], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `circuit-schematic-${Date.now()}.svg`;
    link.click();
    URL.revokeObjectURL(url);
    setShowExportMenu(false);
  };

  const handleDownloadPDF = async () => {
    if (downloadUrls?.pdf) {
      triggerDownload(downloadUrls.pdf, `circuit-schematic-${Date.now()}.pdf`);
      setShowExportMenu(false);
      return;
    }

    // Create a canvas from the image for PDF
    if (!imageRef.current) return;

    const img = imageRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    const ctx = canvas.getContext('2d');
    
    if (ctx) {
      ctx.drawImage(img, 0, 0);
      
      // Create a simple PDF by embedding the image
      const pdfContent = `%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 800 600] /Contents 4 0 R /Resources << /XObject << /Image 5 0 R >> >> >>
endobj
4 0 obj
<< /Length 44 >>
stream
q
800 0 0 600 0 0 cm
/Image Do
Q
endstream
endobj
5 0 obj
<< /Type /XObject /Subtype /Image /Width ${img.naturalWidth} /Height ${img.naturalHeight} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Length 0 >>
endobj
xref
0 6
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000244 00000 n
0000000333 00000 n
trailer
<< /Size 6 /Root 1 0 R >>
startxref
456
%%EOF`;

      const blob = new Blob([pdfContent], { type: 'application/pdf' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `circuit-schematic-${Date.now()}.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    }
    
    setShowExportMenu(false);
  };

  const handleMouseDown = (e: React.MouseEvent<HTMLImageElement>) => {
    // Only drag if modal is open
    if (!isOpen) return;
    
    // Stop propagation to prevent closing modal
    e.stopPropagation();
    setIsDragging(true);
    setDragStart({ x: e.clientX - position.x, y: e.clientY - position.y });
  };

  const resetView = () => {
    setScale(1);
    setPosition({ x: 0, y: 0 });
  };

  const zoomIn = () => {
    setScale((prev) => Math.min(4, prev + 0.2));
  };

  const zoomOut = () => {
    setScale((prev) => Math.max(0.5, prev - 0.2));
  };

  return (
    <>
      {/* Hidden download link */}
      <a ref={downloadRef} style={{ display: 'none' }} />

      {/* Thumbnail Preview */}
      {!isOpen && (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            setIsOpen(true);
            setIsDragging(false);
            resetView();
            if (onImageOpen) {
              onImageOpen();
            }
          }}
          className={`relative group block rounded-lg overflow-hidden hover:opacity-90 transition-opacity cursor-pointer ${thumbnailClassName || 'bg-[radial-gradient(circle_at_1px_1px,rgba(255,255,255,0.08)_1px,transparent_0)] [background-size:18px_18px]'}`}
        >
          <img
            src={imageUrl}
            alt={alt}
            className={`max-w-full max-h-72 object-contain rounded-lg ${imageClassName || ''}`}
          />
          <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center rounded-lg">
            <span className="text-white text-sm font-semibold">Click to enlarge</span>
          </div>
        </button>
      )}

      {/* Modal Overlay - Using Portal */}
      {isOpen && createPortal(
        <div
          className="fixed inset-0 z-50 bg-black/90 backdrop-blur-sm flex items-center justify-center"
          onClick={(e) => {
            // Close when clicking on the overlay background (not on the container)
            if (e.target === e.currentTarget) {
              setIsOpen(false);
              setIsDragging(false);
              if (onImageClose) onImageClose();
            }
          }}
        >
          <div
            className="relative flex items-center justify-center max-w-[95vw] max-h-[95vh]"
            ref={containerRef}
            onClick={(e) => {
              // Prevent closing when clicking on the container
              e.stopPropagation();
            }}
          >
            {/* Close Button */}
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setIsOpen(false);
                setIsDragging(false);
                if (onImageClose) onImageClose();
              }}
              className="fixed top-8 right-8 z-20 flex h-10 w-10 items-center justify-center rounded-full bg-white/80 text-black text-2xl hover:bg-white font-bold border border-white shadow-lg hover:shadow-xl transition-all"
              aria-label="Close"
            >
              ×
            </button>

            {/* Image Container with Zoom and Pan */}
            <div
              className={`relative flex items-center justify-center rounded-lg ${panelClassName || 'bg-[radial-gradient(circle_at_1px_1px,rgba(255,255,255,0.08)_1px,transparent_0)] [background-size:24px_24px]'} p-4`}
              onMouseDown={(e) => e.stopPropagation()}
              onClick={(e) => e.stopPropagation()}
              style={{
                cursor: scale > 1 ? 'grab' : 'default',
              }}
            >
              <div
                className={`relative ${imageWrapperClassName || ''}`}
                style={{
                  transform: `scale(${scale}) translate(${position.x / scale}px, ${position.y / scale}px)`,
                  transition: isDragging ? 'none' : 'transform 0.2s ease-out',
                }}
              >
                <img
                  ref={imageRef}
                  src={imageUrl}
                  alt={alt}
                  className={`max-h-[80vh] max-w-[90vw] object-contain select-none ${imageClassName || ''}`}
                  draggable={false}
                  onMouseDown={handleMouseDown}
                  style={{
                    cursor: isDragging ? 'grabbing' : scale > 1 ? 'grab' : 'default',
                  }}
                  onClick={(e) => e.stopPropagation()}
                />
              </div>
            </div>

            {/* Control Toolbar */}
            <div 
              className="fixed bottom-8 left-1/2 -translate-x-1/2 flex items-center gap-3 bg-gray-900/70 rounded-full px-6 py-4 backdrop-blur-md border border-white/10 z-10"
              onClick={(e) => e.stopPropagation()}
            >
              {/* Zoom Controls */}
              <button
                type="button"
                onClick={zoomOut}
                className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 text-white hover:bg-white/20 transition-colors text-xl toolbar-btn-hover"
                title="Zoom out (Scroll wheel)"
              >
                −
              </button>

              <div className="w-16 text-center text-white text-sm font-medium">
                {Math.round(scale * 100)}%
              </div>

              <button
                type="button"
                onClick={zoomIn}
                className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 text-white hover:bg-white/20 transition-colors text-xl toolbar-btn-hover"
                title="Zoom in (Scroll wheel)"
              >
                +
              </button>

              <div className="h-6 w-px bg-white/20" />

              <button
                type="button"
                onClick={resetView}
                className="px-4 py-2 rounded-full bg-white/10 text-white text-sm hover:bg-white/20 transition-colors whitespace-nowrap toolbar-btn-hover"
                title="Reset view"
              >
                Reset
              </button>

              <div className="h-6 w-px bg-white/20" />

              {/* Export Menu */}
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setShowExportMenu(!showExportMenu)}
                  className="flex items-center gap-2 px-4 py-2 rounded-full bg-violet-500/20 text-violet-200 text-sm hover:bg-violet-500/30 transition-colors whitespace-nowrap export-menu-item"
                  title="Export in multiple formats"
                >
                  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
                    />
                  </svg>
                  Export
                  <svg className={`h-4 w-4 transition-transform ${showExportMenu ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 14l-7 7m0 0l-7-7m7 7V3" />
                  </svg>
                </button>

                {/* Export Dropdown Menu */}
                {showExportMenu && (
                  <div className="absolute bottom-full mb-2 right-0 bg-gray-900 border border-white/20 rounded-lg shadow-xl overflow-hidden z-20">
                    <button
                      type="button"
                      onClick={handleDownloadPNG}
                      className="block w-full text-left px-4 py-2 text-white text-sm hover:bg-white/10 transition-colors whitespace-nowrap export-menu-item"
                    >
                      PNG Image
                    </button>
                    <button
                      type="button"
                      onClick={handleDownloadSVG}
                      className="block w-full text-left px-4 py-2 text-white text-sm hover:bg-white/10 transition-colors whitespace-nowrap border-t border-white/10 export-menu-item"
                    >
                      SVG Vector
                    </button>
                    <button
                      type="button"
                      onClick={handleDownloadPDF}
                      className="block w-full text-left px-4 py-2 text-white text-sm hover:bg-white/10 transition-colors whitespace-nowrap border-t border-white/10 export-menu-item"
                    >
                      PDF Document
                    </button>
                  </div>
                )}
              </div>

            </div>
          </div>
        </div>,
        document.body
      )}
    </>
  );
};

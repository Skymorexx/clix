import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent, MouseEvent, WheelEvent as ReactWheelEvent } from 'react'
import {
  getDocument,
  GlobalWorkerOptions,
  type PDFDocumentProxy,
  type PDFPageProxy,
} from 'pdfjs-dist'
// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore - handled by Vite asset plugin
import pdfWorker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'

GlobalWorkerOptions.workerSrc = pdfWorker

interface TemplateDesignerFieldOption {
  id: number
  label: string
  hasLayout: boolean
}

interface TemplateSelectionPayload {
  fieldIndex: number
  selection: { page: number; bbox: [number, number, number, number] }
  shouldClose: boolean
}

interface TemplateDesignerProps {
  isOpen: boolean
  fields: TemplateDesignerFieldOption[]
  activeFieldIndex: number | null
  onChangeActiveField: (index: number) => void
  onClose: () => void
  onConfirm: (payload: TemplateSelectionPayload) => void
  initialPage?: number
}

interface Rect {
  x: number
  y: number
  width: number
  height: number
}

const MIN_RECT_SIZE = 8
const DEFAULT_SCALE = 1.5

const TemplateDesigner = ({
  isOpen,
  fields,
  activeFieldIndex,
  onChangeActiveField,
  onClose,
  onConfirm,
  initialPage = 1,
}: TemplateDesignerProps) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const overlayRef = useRef<HTMLCanvasElement | null>(null)
  const [pdfUrl, setPdfUrl] = useState<string | null>(null)
  const [pdfDoc, setPdfDoc] = useState<PDFDocumentProxy | null>(null)
  const [pageNumber, setPageNumber] = useState(initialPage)
  const [scale, setScale] = useState(DEFAULT_SCALE)
  const [isDrawing, setIsDrawing] = useState(false)
  const [startPoint, setStartPoint] = useState<{ x: number; y: number } | null>(null)
  const [currentRect, setCurrentRect] = useState<Rect | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [infoMessage, setInfoMessage] = useState<string | null>(null)
  const [autoClose, setAutoClose] = useState(true)

  const cleanup = () => {
    if (pdfUrl) {
      URL.revokeObjectURL(pdfUrl)
    }
    setPdfUrl(null)
    setPdfDoc(null)
    setPageNumber(initialPage)
    setCurrentRect(null)
    setStartPoint(null)
    setIsDrawing(false)
    setScale(DEFAULT_SCALE)
    const overlay = overlayRef.current
    if (overlay) {
      const ctx = overlay.getContext('2d')
      ctx?.clearRect(0, 0, overlay.width, overlay.height)
    }
  }

  const handleClose = () => {
    cleanup()
    onClose()
  }

  useEffect(() => {
    if (isOpen) {
      setAutoClose(true)
      setError(null)
      setInfoMessage(null)

      if ((activeFieldIndex === null || activeFieldIndex >= fields.length) && fields.length > 0) {
        onChangeActiveField(0)
      }
    } else {
      cleanup()
    }
  }, [isOpen, fields, activeFieldIndex, onChangeActiveField])

  useEffect(() => {
    if (isOpen && initialPage !== undefined) {
      setPageNumber(initialPage)
    }
  }, [initialPage, isOpen])

  useEffect(() => () => cleanup(), [])

  useEffect(() => {
    if (pdfDoc) {
      renderPage(pageNumber)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pdfDoc, pageNumber, scale])

  const handleFileSelect = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) {
      return
    }

    if (pdfUrl) {
      URL.revokeObjectURL(pdfUrl)
    }

    const objectUrl = URL.createObjectURL(file)
    setPdfUrl(objectUrl)

    try {
      const loadingTask = getDocument(objectUrl)
      const loadedPdf = await loadingTask.promise
      setPdfDoc(loadedPdf)
      setPageNumber(1)
      setError(null)
      setTimeout(() => renderPage(1), 0)
    } catch (loadingError) {
      console.error('Failed to load PDF:', loadingError)
      setError('Failed to load PDF. Please try a different file.')
    }
  }

  const renderPage = async (pageNum: number) => {
    if (!pdfDoc) {
      setError('Upload a PDF before drawing.')
      return
    }

    try {
      const page: PDFPageProxy = await pdfDoc.getPage(pageNum)
      const viewport = page.getViewport({ scale })
      const canvas = canvasRef.current
      const overlay = overlayRef.current
      if (!canvas || !overlay) return

      const context = canvas.getContext('2d')
      const overlayCtx = overlay.getContext('2d')
      if (!context || !overlayCtx) return

      canvas.width = viewport.width
      canvas.height = viewport.height

      overlay.width = viewport.width
      overlay.height = viewport.height
      overlayCtx.clearRect(0, 0, overlay.width, overlay.height)

      await page.render({
        canvasContext: context,
        viewport,
      }).promise
    } catch (renderError) {
      console.error('Error rendering page:', renderError)
      setError('An error occurred while rendering the page.')
    }
  }

  const drawOverlayRect = (rect: Rect | null) => {
    const overlay = overlayRef.current
    if (!overlay) return

    const ctx = overlay.getContext('2d')
    if (!ctx) return

    ctx.clearRect(0, 0, overlay.width, overlay.height)

    if (!rect) {
      return
    }

    ctx.strokeStyle = '#ff6b3d'
    ctx.lineWidth = 2
    ctx.fillStyle = 'rgba(255, 107, 61, 0.2)'
    ctx.strokeRect(rect.x, rect.y, rect.width, rect.height)
    ctx.fillRect(rect.x, rect.y, rect.width, rect.height)
  }

  const canvasCoordinates = (event: MouseEvent<HTMLCanvasElement, globalThis.MouseEvent>) => {
    const canvas = overlayRef.current
    if (!canvas) {
      return { x: 0, y: 0 }
    }

    const rect = canvas.getBoundingClientRect()

    // Calculate scale between displayed size and actual canvas size
    const scaleX = canvas.width / rect.width
    const scaleY = canvas.height / rect.height

    // Get mouse position relative to canvas and scale to canvas coordinates
    const x = (event.clientX - rect.left) * scaleX
    const y = (event.clientY - rect.top) * scaleY

    return { x, y }
  }

  const handleMouseDown = (event: MouseEvent<HTMLCanvasElement, globalThis.MouseEvent>) => {
    if (!pdfDoc) {
      setError('Upload a PDF before drawing.')
      return
    }
    if (!fields.length) {
      setError('Add at least one field before drawing.')
      return
    }

    setIsDrawing(true)
    setInfoMessage(null)
    const coords = canvasCoordinates(event)
    setStartPoint(coords)
    setCurrentRect({ x: coords.x, y: coords.y, width: 0, height: 0 })
  }

  const handleMouseMove = (event: MouseEvent<HTMLCanvasElement, globalThis.MouseEvent>) => {
    if (!isDrawing || !startPoint) return

    const coords = canvasCoordinates(event)
    const rect: Rect = {
      x: Math.min(coords.x, startPoint.x),
      y: Math.min(coords.y, startPoint.y),
      width: Math.abs(coords.x - startPoint.x),
      height: Math.abs(coords.y - startPoint.y),
    }
    setCurrentRect(rect)
    drawOverlayRect(rect)
  }

  const handleMouseUp = () => {
    if (!isDrawing || !currentRect || currentRect.width < MIN_RECT_SIZE || currentRect.height < MIN_RECT_SIZE) {
      setIsDrawing(false)
      setStartPoint(null)
      setCurrentRect(null)
      drawOverlayRect(null)
      return
    }

    if (!fields.length) {
      setError('Add at least one field before drawing.')
      return
    }

    const targetFieldIndex =
      activeFieldIndex !== null && activeFieldIndex < fields.length ? activeFieldIndex : 0

    const fieldMeta = fields[targetFieldIndex]
    if (!fieldMeta) {
      setError('Select a target field before drawing.')
      return
    }

    const normalizedBbox: [number, number, number, number] = [
      currentRect.x / scale,
      currentRect.y / scale,
      (currentRect.x + currentRect.width) / scale,
      (currentRect.y + currentRect.height) / scale,
    ]

    onConfirm({
      fieldIndex: targetFieldIndex,
      selection: { page: pageNumber, bbox: normalizedBbox },
      shouldClose: autoClose,
    })

    setIsDrawing(false)
    setStartPoint(null)
    setCurrentRect(null)
    drawOverlayRect(null)
    setError(null)

    if (autoClose) {
      handleClose()
    } else {
      setInfoMessage(`${fieldMeta.label} selection saved.`)
    }
  }

  const handleWheel = (event: ReactWheelEvent<HTMLDivElement>) => {
    if (!event.ctrlKey) return
    event.preventDefault()
    const delta = event.deltaY > 0 ? -0.1 : 0.1
    setScale((prev) => {
      const next = Math.min(Math.max(prev + delta, 0.5), 3)
      return Number(next.toFixed(2))
    })
  }

  if (!isOpen) {
    return null
  }

  const hasPdfLoaded = Boolean(pdfDoc)
  const activeField =
    activeFieldIndex !== null && activeFieldIndex < fields.length
      ? fields[activeFieldIndex]
      : null

  return (
    <div className="template-designer-overlay">
      <div className="template-designer-modal">
        <div className="template-designer-header">
          <h3>PDF Template Designer</h3>
          <button className="btn-secondary" onClick={handleClose}>
            Close
          </button>
        </div>

        <div className="template-designer-toolbar">
          <label className="btn-secondary">
            Upload PDF
            <input type="file" accept="application/pdf" onChange={handleFileSelect} />
          </label>

          <div className="designer-control">
            <span>Field:</span>
            <select
              value={activeFieldIndex !== null ? activeField?.id ?? '' : ''}
              onChange={(event) => { const nextIndex = Number(event.target.value); if (Number.isNaN(nextIndex)) { return; } onChangeActiveField(nextIndex); }}
              disabled={!fields.length}
            >
              {!fields.length && <option value="">No fields available</option>}
              {fields.length > 0 && activeFieldIndex === null && <option value="">Select field</option>}
              {fields.map((field, index) => (
                <option key={field.id} value={index}>
                  {field.label}
                  {field.hasLayout ? ' ✓' : ''}
                </option>
              ))}
            </select>
          </div>

          <div className="designer-control">
            <span>Page:</span>
            <button
              className="btn-secondary"
              onClick={() => setPageNumber((prev) => Math.max(prev - 1, 1))}
              disabled={!hasPdfLoaded || pageNumber <= 1}
            >
              Previous
            </button>
            <span className="page-indicator">
              {hasPdfLoaded ? `${pageNumber} / ${pdfDoc?.numPages ?? 0}` : '-'}
            </span>
            <button
              className="btn-secondary"
              onClick={() =>
                setPageNumber((prev) => (pdfDoc ? Math.min(prev + 1, pdfDoc.numPages) : prev))
              }
              disabled={!hasPdfLoaded || (pdfDoc ? pageNumber >= pdfDoc.numPages : true)}
            >
              Next
            </button>
          </div>

          <div className="designer-control">
            <span>Zoom:</span>
            <input
              type="range"
              min="0.5"
              max="3"
              step="0.1"
              value={scale}
              onChange={(event) => setScale(Number(event.target.value))}
              disabled={!hasPdfLoaded}
            />
            <span>{Math.round(scale * 100)}%</span>
          </div>

          <div className="designer-control checkbox-inline">
            <label>
              <input
                type="checkbox"
                checked={autoClose}
                onChange={(event) => setAutoClose(event.target.checked)}
              />
              Close after saving
            </label>
          </div>
        </div>

        {error && <div className="alert error">{error}</div>}
        {infoMessage && !autoClose && <div className="alert info">{infoMessage}</div>}

        <div className="template-designer-canvas-wrapper" onWheel={handleWheel}>
          <div className="template-designer-canvas">
            <canvas ref={canvasRef} className="pdf-canvas" />
            <canvas
              ref={overlayRef}
              className="overlay-canvas"
              onMouseDown={handleMouseDown}
              onMouseMove={handleMouseMove}
              onMouseUp={handleMouseUp}
            />
            {!hasPdfLoaded && <div className="canvas-placeholder">Upload a PDF to begin.</div>}
          </div>
          <div className="template-designer-instructions">
            <ol>
              <li>Upload the PDF file for this template.</li>
              <li>Select the target field you want to map.</li>
              <li>Navigate to the correct page and adjust the zoom if needed.</li>
              <li>Drag on the PDF canvas to draw the capture area.</li>
              <li>Release the mouse to save the area for the selected field.</li>
            </ol>
          </div>
        </div>
      </div>
    </div>
  )
}

export default TemplateDesigner













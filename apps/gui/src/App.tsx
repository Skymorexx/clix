import { useState, useRef, useMemo, useCallback } from 'react'
import { readBinaryFile } from '@tauri-apps/api/fs'
import './App.css'
import TemplateDesigner from './components/TemplateDesigner'

interface ParseResult {
  status: string
  filename: string
  schema: string | null
  parsed_data: any
  mapped_data?: any
  validation?: {
    is_valid: boolean
    errors: string[]
  }
}

interface Schema {
  name: string
  version: string
  description: string
}

interface FieldLayoutDraft {
  page: number
  bbox: [number, number, number, number]
  anchorText?: string
  anchorTolerance?: number
  offsetX?: number
  offsetY?: number
  width?: number
  height?: number
}

interface SchemaFieldDraft {
  name: string
  excel_column: string
  type: string
  required: boolean
  description: string
  minLength: string
  maxLength: string
  allowedValues: string
  layout?: FieldLayoutDraft | null
}

interface SchemaBuilderState {
  name: string
  description: string
  version: string
  overwrite: boolean
  fields: SchemaFieldDraft[]
}
interface TemplateSelectionResult {
  fieldIndex: number
  selection: {
    page: number
    bbox: [number, number, number, number]
  }
  shouldClose: boolean
}


const API_BASE_URL = 'http://localhost:8000/api/v1'

function App() {
  const createEmptyField = (): SchemaFieldDraft => ({
    name: '',
    excel_column: '',
    type: 'string',
    required: false,
    description: '',
    minLength: '',
    maxLength: '',
    allowedValues: '',
    layout: null,
  })

  const toBlob = (data: Uint8Array, mimeType = 'application/octet-stream') => {
    const buffer = new ArrayBuffer(data.byteLength)
    new Uint8Array(buffer).set(data)
    return new Blob([buffer], { type: mimeType })
  }

  const [selectedFiles, setSelectedFiles] = useState<string[]>([])
  const [schema, setSchema] = useState<string>('')
  const [availableSchemas, setAvailableSchemas] = useState<Schema[]>([])
  const [parseResults, setParseResults] = useState<ParseResult[]>([])
  const [loading, setLoading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [useOcr, setUseOcr] = useState(false)
  const [batchMode, setBatchMode] = useState(false)
  const [dragOver, setDragOver] = useState(false)
  const [isSchemaBuilderOpen, setSchemaBuilderOpen] = useState(false)
  const [isTemplateDesignerOpen, setTemplateDesignerOpen] = useState(false)
  const [templateDesignerFieldIndex, setTemplateDesignerFieldIndex] = useState<number | null>(null)
  const [schemaBuilder, setSchemaBuilder] = useState<SchemaBuilderState>(() => ({
    name: '',
    description: '',
    version: '1.0.0',
    overwrite: false,
    fields: [createEmptyField()],
  }))
  const [schemaSaveMessage, setSchemaSaveMessage] = useState<string | null>(null)
  const [schemaSaveError, setSchemaSaveError] = useState<string | null>(null)
  const dropZoneRef = useRef<HTMLDivElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
    const templateDesignerFields = useMemo(
  () =>
    schemaBuilder.fields.map((field, index) => ({
      id: index,
      label: field.excel_column?.trim() || field.name || 'Alan ' + (index + 1),
      hasLayout: Boolean(field.layout?.bbox),
    })),
  [schemaBuilder.fields],
)

  const handleTemplateFieldChange = useCallback((index: number) => {
  if (Number.isNaN(index)) {
    return
  }
  setTemplateDesignerFieldIndex(index)
}, [])
  const fetchSchemas = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/schemas`, {
        method: 'GET',
      })

      if (response.ok) {
        const data = await response.json()
        setAvailableSchemas(data.schemas || [])
      } else {
        console.error('Failed to load schemas:', response.statusText)
      }
    } catch (error) {
      console.error('Error fetching schemas:', error)
    }
  }

  const resetSchemaBuilder = () => {
    setSchemaBuilder({
      name: '',
      description: '',
      version: '1.0.0',
      overwrite: false,
      fields: [createEmptyField()],
    })
  }

  const toggleSchemaBuilder = () => {
    setSchemaSaveMessage(null)
    setSchemaSaveError(null)
    setSchemaBuilderOpen((prev) => !prev)
  }

  const handleSchemaFieldChange = (
    index: number,
    key: keyof SchemaFieldDraft,
    value: string | boolean,
  ) => {
    setSchemaBuilder((prev) => {
      const nextFields = prev.fields.map((field, idx) =>
        idx === index
          ? {
              ...field,
              [key]: value as SchemaFieldDraft[keyof SchemaFieldDraft],
            }
          : field,
      )

      return {
        ...prev,
        fields: nextFields,
      }
    })
  }

  const addSchemaField = () => {
    setSchemaBuilder((prev) => ({
      ...prev,
      fields: [...prev.fields, createEmptyField()],
    }))
  }

  const removeSchemaField = (index: number) => {
    setSchemaBuilder((prev) => {
      if (prev.fields.length === 1) {
        return prev
      }
      const nextFields = prev.fields.filter((_, idx) => idx !== index)
      return {
        ...prev,
        fields: nextFields,
      }
    })
    setTemplateDesignerFieldIndex((prev) => {
      if (prev === null) {
        return prev
      }
      if (prev === index) {
        const nextLength = schemaBuilder.fields.length - 1
        return nextLength > 0 ? Math.min(prev, nextLength - 1) : null
      }
      if (prev > index) {
        return prev - 1
      }
      return prev
    })
  }

  const openTemplateDesignerForField = (index: number) => {
    setTemplateDesignerFieldIndex(index)
    setTemplateDesignerOpen(true)
  }

  const closeTemplateDesigner = () => {
    setTemplateDesignerOpen(false)
    setTemplateDesignerFieldIndex(null)
  }

  const applyTemplateSelection = ({
    fieldIndex,
    selection,
    shouldClose,
  }: TemplateSelectionResult) => {
    setSchemaBuilder((prev) => {
      const fields = prev.fields.map((field, idx) => {
        if (idx !== fieldIndex) {
          return field
        }
        const existingLayout = field.layout ?? {}
        return {
          ...field,
          layout: {
            ...existingLayout,
            page: selection.page,
            bbox: selection.bbox,
          },
        }
      })

      return {
        ...prev,
        fields,
      }
    })

    setTemplateDesignerFieldIndex(fieldIndex)

    if (shouldClose) {
      closeTemplateDesigner()
    }
  }

  const clearFieldLayout = (index: number) => {
    setSchemaBuilder((prev) => ({
      ...prev,
      fields: prev.fields.map((field, idx) =>
        idx === index
          ? {
              ...field,
              layout: null,
            }
          : field,
      ),
    }))
  }

  const handleSchemaSave = async () => {
    setSchemaSaveMessage(null)
    setSchemaSaveError(null)

    const trimmedName = schemaBuilder.name.trim()
    if (!trimmedName) {
      setSchemaSaveError('Schema adı zorunludur.')
      return
    }

    const preparedFields = schemaBuilder.fields
      .map((field) => {
        const trimmedFieldName = field.name.trim()
        if (!trimmedFieldName) {
          return null
        }

        const validation: Record<string, unknown> = {}
        const minNumber = Number(field.minLength)
        const maxNumber = Number(field.maxLength)

        if (field.minLength && !Number.isNaN(minNumber)) {
          validation.min_length = minNumber
        }

        if (field.maxLength && !Number.isNaN(maxNumber)) {
          validation.max_length = maxNumber
        }

        if (field.allowedValues.trim()) {
          const values = field.allowedValues
            .split(',')
            .map((item) => item.trim())
            .filter(Boolean)
          if (values.length > 0) {
            validation.allowed_values = values
          }
        }

        const payload: Record<string, unknown> = {
          name: trimmedFieldName,
          type: field.type,
          required: field.required,
          description: field.description.trim() || undefined,
          excel_column: field.excel_column.trim() || trimmedFieldName,
        }

        if (Object.keys(validation).length > 0) {
          payload.validation = validation
        }

        if (field.layout?.bbox) {
          payload.layout = {
            page: field.layout.page,
            bbox: field.layout.bbox,
            anchor_text: field.layout.anchorText || undefined,
            anchor_tolerance: field.layout.anchorTolerance,
            offset_x: field.layout.offsetX,
            offset_y: field.layout.offsetY,
            width: field.layout.width,
            height: field.layout.height,
          }
        }

        return payload
      })
      .filter((field): field is Record<string, unknown> => field !== null)

    if (preparedFields.length === 0) {
      setSchemaSaveError('En az bir alan eklemelisiniz.')
      return
    }

    const requestBody = {
      name: trimmedName,
      description: schemaBuilder.description.trim() || undefined,
      version: schemaBuilder.version.trim() || '1.0.0',
      overwrite: schemaBuilder.overwrite,
      fields: preparedFields,
    }

    try {
      const response = await window.fetch(`${API_BASE_URL}/schemas`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      })

      if (response.ok) {
        setSchemaSaveMessage(
          schemaBuilder.overwrite
            ? 'Schema başarıyla güncellendi.'
            : 'Schema başarıyla kaydedildi.',
        )
        setSchemaSaveError(null)
        setSchema(trimmedName)
        await fetchSchemas()
        resetSchemaBuilder()
        setSchemaBuilderOpen(false)
      } else {
        let errorMessage = 'Schema kaydedilirken hata oluştu.'
        try {
          const errorData = await response.json()
          if (typeof errorData.detail === 'string') {
            errorMessage = errorData.detail
          } else if (errorData.detail?.message) {
            errorMessage = errorData.detail.message
          }
        } catch {
          // ignore parse errors
        }
        setSchemaSaveError(errorMessage)
      }
    } catch (error) {
      console.error('Schema save failed:', error)
      setSchemaSaveError('Schema kaydedilirken beklenmeyen bir hata oluştu.')
    }
  }

  // Drag & Drop handlers
  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragOver(true)
  }

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragOver(false)
  }

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragOver(false)

    const files = Array.from(e.dataTransfer.files)
    const validFiles = files.filter((file) => {
      const ext = file.name.split('.').pop()?.toLowerCase()
      return ['pdf', 'docx', 'xlsx', 'xls'].includes(ext || '')
    })

    if (validFiles.length > 0) {
      // For drag & drop, we'll process files directly since we have File objects
      const filePaths: string[] = []
      for (const file of validFiles) {
        // Create a temporary URL/path reference
        filePaths.push(file.name)
      }
      setSelectedFiles(filePaths)

      // Store the actual File objects for later processing
      ;(window as any).__droppedFiles = validFiles
    }
  }

  const handleSelectFiles = () => {
    // Trigger the hidden file input
    fileInputRef.current?.click()
  }

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (files && files.length > 0) {
      const fileArray = Array.from(files)
      const filePaths = fileArray.map(f => f.name)
      setSelectedFiles(filePaths)
      setParseResults([])
      // Store the actual File objects for processing
      ;(window as any).__droppedFiles = fileArray
    }
  }

  const removeFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index))
  }

  const handleParse = async () => {
    if (selectedFiles.length === 0) return

    setLoading(true)
    setProgress(0)
    setParseResults([])

    try {
      if (batchMode && selectedFiles.length > 1) {
        await parseBatch()
      } else {
        const total = selectedFiles.length
        for (let i = 0; i < selectedFiles.length; i++) {
          await parseSingleFile(selectedFiles[i], i)
          setProgress(((i + 1) / total) * 100)
        }
      }
    } catch (error) {
      console.error('Error parsing:', error)
    } finally {
      setLoading(false)
      setProgress(100)
    }
  }

  const parseSingleFile = async (filePath: string, fileIndex: number) => {
    try {
      let fileContent: Uint8Array
      let filename: string

      // Check if we have dropped files
      const droppedFiles = (window as any).__droppedFiles
      if (droppedFiles && droppedFiles[fileIndex]) {
        const file = droppedFiles[fileIndex]
        filename = file.name
        const arrayBuffer = await file.arrayBuffer()
        fileContent = new Uint8Array(arrayBuffer)
      } else {
        // Read file from path
        fileContent = await readBinaryFile(filePath)
        filename = filePath.split(/[\\/]/).pop() || 'unknown'
      }

      const fileExt = filename.split('.').pop()?.toLowerCase()

      let endpoint = ''
      if (fileExt === 'pdf') {
        endpoint = '/parse/pdf'
      } else if (fileExt === 'docx') {
        endpoint = '/parse/docx'
      } else if (fileExt === 'xlsx' || fileExt === 'xls') {
        endpoint = '/parse/excel'
      } else {
        console.error('Unsupported file type:', fileExt)
        return
      }

      const formData = new FormData()
      const blob = toBlob(fileContent)
      formData.append('file', blob, filename)

      let url = `${API_BASE_URL}${endpoint}`
      const params = new URLSearchParams()
      if (schema) params.append('schema_name', schema)
      if (useOcr && fileExt === 'pdf') params.append('use_ocr', 'true')
      if (params.toString()) url += `?${params.toString()}`

      const response = await window.fetch(url, {
        method: 'POST',
        body: formData,
      })

      if (response.ok) {
        const result = await response.json()
        setParseResults((prev) => [...prev, result])
      } else {
        console.error('Parse failed:', response.statusText)
      }
    } catch (error) {
      console.error('Error parsing file:', error)
    }
  }

  const parseBatch = async () => {
    try {
      const formData = new FormData()
      const droppedFiles = (window as any).__droppedFiles

      if (droppedFiles) {
        for (const file of droppedFiles) {
          formData.append('files', file, file.name)
        }
      } else {
        for (const filePath of selectedFiles) {
          const fileContent = await readBinaryFile(filePath)
          const filename = filePath.split(/[\\/]/).pop() || 'unknown'
          const blob = toBlob(fileContent)
          formData.append('files', blob, filename)
        }
      }

      let url = `${API_BASE_URL}/parse/batch`
      const params = new URLSearchParams()
      if (schema) params.append('schema_name', schema)
      if (useOcr) params.append('use_ocr', 'true')
      if (params.toString()) url += `?${params.toString()}`

      const response = await window.fetch(url, {
        method: 'POST',
        body: formData,
      })

      if (response.ok) {
        const result = await response.json()
        setParseResults(result.results || [])
      } else {
        console.error('Batch parse failed:', response.statusText)
      }
    } catch (error) {
      console.error('Error in batch parsing:', error)
    }
  }

  // Export functions
  const exportToJSON = () => {
    const jsonStr = JSON.stringify(parseResults, null, 2)
    const blob = new Blob([jsonStr], { type: 'application/json' })
    downloadBlob(blob, 'parse-results.json')
  }

  const exportToCSV = () => {
    if (parseResults.length === 0) return

    const headers = ['Filename', 'Status', 'Schema', 'Valid']
    const rows = parseResults.map((r) => [
      r.filename,
      r.status,
      r.schema || 'N/A',
      r.validation?.is_valid ? 'Yes' : 'No',
    ])

    const csvContent = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
    const blob = new Blob([csvContent], { type: 'text/csv' })
    downloadBlob(blob, 'parse-results.csv')
  }

const exportToExcel = async () => {
    if (parseResults.length === 0) return

    // Prepare data for Excel export
    const excelData = parseResults.map((result) => {
      return result.mapped_data?.data || result.parsed_data?.key_value_pairs || {}
    })

    // Use first result's schema if available
    const schemaName = parseResults[0]?.schema

    try {
      const response = await window.fetch(`${API_BASE_URL}/export/excel`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          data: excelData,
          schema_name: schemaName,
          filename: 'clix-export.xlsx'
        }),
      })

      if (response.ok) {
        const blob = await response.blob()
        downloadBlob(blob, 'clix-export.xlsx')
      } else {
        console.error('Excel export failed:', response.statusText)
        alert('Excel export başarısız oldu. Lütfen tekrar deneyin.')
      }
    } catch (error) {
      console.error('Error exporting to Excel:', error)
      alert('Excel export sırasında hata oluştu.')
    }
  }

  const downloadBlob = (blob: Blob, filename: string) => {
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  const getFileIcon = (filename: string) => {
    const ext = filename.split('.').pop()?.toLowerCase()
    switch (ext) {
      case 'pdf':
        return '📊ââ'
      case 'docx':
        return '📊â'
      case 'xlsx':
      case 'xls':
        return '📊'
      default:
        return '📊âŞ½'
    }
  }

  return (
    <div className="container">
      <div className="header">
        <h1>CLIX</h1>
        <p>CLInical forms to eXcel - Klinik Formları Excel'e Dönüştürme Aracı</p>
      </div>

      <div className="card">
        <h2>Dosya Yükle</h2>

        <div className="checkbox-label" style={{ marginBottom: '1rem' }}>
          <input
            type="checkbox"
            checked={batchMode}
            onChange={(e) => setBatchMode(e.target.checked)}
          />
          Toplu İşleme Modu
        </div>

        {/* Hidden file input */}
        <input
          ref={fileInputRef}
          type="file"
          multiple={batchMode}
          accept=".pdf,.docx,.xlsx,.xls"
          onChange={handleFileInputChange}
          style={{ display: 'none' }}
        />

        <div
          ref={dropZoneRef}
          className={`upload-area ${dragOver ? 'drag-over' : ''}`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={handleSelectFiles}
        >
          <div className="upload-icon">📊â</div>
          <div className="upload-text">
            Dosyaları sürükleyip bırakın veya tıklayın
          </div>
          <div className="upload-hint">PDF, DOCX, XLSX veya XLS dosyaları</div>
        </div>

        {selectedFiles.length > 0 && (
          <div className="file-list">
            {selectedFiles.map((file, idx) => (
              <div key={idx} className="file-item">
                <div className="file-info-text">
                  <span className="file-icon">{getFileIcon(file)}</span>
                  <span>{file.split(/[\\/]/).pop()}</span>
                </div>
                <span className="file-remove" onClick={() => removeFile(idx)}>
                  ✓â¢
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <h2>Schema</h2>
        <select value={schema} onChange={(e) => setSchema(e.target.value)}>
          <option value="">Otomatik Algılama</option>
          {availableSchemas.map((s) => (
            <option key={s.name} value={s.name}>
              {s.name} - {s.description}
            </option>
          ))}
        </select>
      </div>

      <div className="card">
        <h2>Schema Tasarımcısı</h2>
        <p className="card-subtitle">
          Excel sütun başlıklarını ve alan tiplerini kolayca tanımlayın.
        </p>
        <p className="card-subtitle">
          Her alanın içindeki <strong>"PDF'de Alan Seç"</strong> butonuna tıklayarak Template
          Designer penceresini açabilir ve PDF üzerinde kutu çizerek alanı bağlayabilirsiniz.
        </p>
        <div className="schema-builder-actions">
          <button onClick={toggleSchemaBuilder} className="btn-secondary">
            {isSchemaBuilderOpen ? 'Schema Tasarımını Gizle' : 'Yeni Schema Oluştur'}
          </button>
        </div>

        {schemaSaveMessage && <div className="alert success">{schemaSaveMessage}</div>}
        {schemaSaveError && <div className="alert error">{schemaSaveError}</div>}

        {isSchemaBuilderOpen && (
          <div className="schema-builder">
            <div className="schema-builder-grid">
              <div className="input-group">
                <label>Schema Adı*</label>
                <input
                  type="text"
                  value={schemaBuilder.name}
                  onChange={(e) => setSchemaBuilder((prev) => ({ ...prev, name: e.target.value }))}
                  placeholder="ör. hasta_bilgi_formu"
                />
              </div>
              <div className="input-group">
                <label>Versiyon</label>
                <input
                  type="text"
                  value={schemaBuilder.version}
                  onChange={(e) => setSchemaBuilder((prev) => ({ ...prev, version: e.target.value }))}
                  placeholder="1.0.0"
                />
              </div>
              <div className="input-group checkbox-inline">
                <label>
                  <input
                    type="checkbox"
                    checked={schemaBuilder.overwrite}
                    onChange={(e) =>
                      setSchemaBuilder((prev) => ({ ...prev, overwrite: e.target.checked }))
                    }
                  />
                  Mevcut şemayı aynı adla güncelle
                </label>
              </div>
            </div>

            <div className="input-group">
              <label>Açıklama</label>
              <textarea
                value={schemaBuilder.description}
                onChange={(e) =>
                  setSchemaBuilder((prev) => ({ ...prev, description: e.target.value }))
                }
                placeholder="Bu şema hangi form için kullanılacak?"
              />
            </div>

            <div className="schema-fields">
              {schemaBuilder.fields.map((field, index) => (
                <div key={index} className="schema-field-card">
                  <div className="schema-field-header">
                    <strong>Alan {index + 1}</strong>
                    {schemaBuilder.fields.length > 1 && (
                      <button
                        type="button"
                        className="link-button"
                        onClick={() => removeSchemaField(index)}
                      >
                        Kaldır
                      </button>
                    )}
                  </div>
                  <div className="schema-field-grid">
                    <div className="input-group">
                      <label>Alan Adı*</label>
                      <input
                        type="text"
                        value={field.name}
                        onChange={(e) => handleSchemaFieldChange(index, 'name', e.target.value)}
                        placeholder="ör. ad_soyad"
                      />
                    </div>
                    <div className="input-group">
                      <label>Excel Sütun Başlığı</label>
                      <input
                        type="text"
                        value={field.excel_column}
                        onChange={(e) =>
                          handleSchemaFieldChange(index, 'excel_column', e.target.value)
                        }
                        placeholder="ör. Ad Soyad"
                      />
                    </div>
                    <div className="input-group">
                      <label>Alan Tipi</label>
                      <select
                        value={field.type}
                        onChange={(e) => handleSchemaFieldChange(index, 'type', e.target.value)}
                      >
                        <option value="string">Metin</option>
                        <option value="text">Uzun Metin</option>
                        <option value="number">Sayı</option>
                        <option value="date">Tarih</option>
                        <option value="email">E-posta</option>
                        <option value="phone">Telefon</option>
                      </select>
                    </div>
                    <div className="input-group checkbox-inline">
                      <label>
                        <input
                          type="checkbox"
                          checked={field.required}
                          onChange={(e) => handleSchemaFieldChange(index, 'required', e.target.checked)}
                        />
                        Zorunlu
                      </label>
                    </div>
                  </div>
                  <div className="schema-field-grid">
                    <div className="input-group">
                      <label>Açıklama</label>
                      <input
                        type="text"
                        value={field.description}
                        onChange={(e) =>
                          handleSchemaFieldChange(index, 'description', e.target.value)
                        }
                        placeholder="Kısa açıklama"
                      />
                    </div>
                    <div className="input-group">
                      <label>Min Karakter</label>
                      <input
                        type="number"
                        value={field.minLength}
                        onChange={(e) => handleSchemaFieldChange(index, 'minLength', e.target.value)}
                        min={0}
                      />
                    </div>
                    <div className="input-group">
                      <label>Maks Karakter</label>
                      <input
                        type="number"
                        value={field.maxLength}
                        onChange={(e) => handleSchemaFieldChange(index, 'maxLength', e.target.value)}
                        min={0}
                      />
                    </div>
                    <div className="input-group">
                      <label>İzinli Değerler (virgülle ayırın)</label>
                      <input
                        type="text"
                        value={field.allowedValues}
                        onChange={(e) =>
                          handleSchemaFieldChange(index, 'allowedValues', e.target.value)
                        }
                        placeholder="ör. A+,A-,B+,B-"
                      />
                    </div>
                  </div>
                  <div className="schema-field-actions">
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => openTemplateDesignerForField(index)}
                    >
                      PDF'de Alan Seç
                    </button>
                    {field.layout?.bbox && (
                      <div className="layout-summary">
                        <span>
                          <strong>Sayfa:</strong> {field.layout.page}
                        </span>
                        <span>
                          <strong>Genişlik:</strong>{' '}
                          {Math.max(field.layout.bbox[2] - field.layout.bbox[0], 0).toFixed(1)}
                        </span>
                        <span>
                          <strong>Yükseklik:</strong>{' '}
                          {Math.max(field.layout.bbox[3] - field.layout.bbox[1], 0).toFixed(1)}
                        </span>
                        <button
                          type="button"
                          className="link-button"
                          onClick={() => clearFieldLayout(index)}
                        >
                          Alanı Temizle
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <div className="schema-builder-actions">
              <button type="button" className="btn-secondary" onClick={addSchemaField}>
                Alan Ekle
              </button>
              <button type="button" className="btn-primary" onClick={handleSchemaSave}>
                Schema'yı Kaydet
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <h2>Ayarlar</h2>
        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={useOcr}
            onChange={(e) => setUseOcr(e.target.checked)}
          />
          OCR Kullan (Taranmış PDF'ler için)
        </label>
      </div>

      <div className="card" style={{ textAlign: 'center' }}>
        <button
          onClick={handleParse}
          disabled={selectedFiles.length === 0 || loading}
          className="btn-primary"
          style={{ fontSize: '1.1rem', padding: '1rem 3rem' }}
        >
          {loading && <span className="spinner"></span>}
          {loading ? 'İşleniyor...' : '📊 Parse Et'}
        </button>
      </div>

      {loading && (
        <div className="progress-container">
          <div className="progress-bar">
            <div className="progress-fill" style={{ width: `${progress}%` }}></div>
          </div>
          <div className="progress-text">{Math.round(progress)}% tamamlandı</div>
        </div>
      )}

      {parseResults.length > 0 && (
        <div className="results-container">
          <div className="results-header">
            <h2>📊 Sonuçlar ({parseResults.length})</h2>
            <div className="export-buttons">
              <button onClick={exportToJSON} className="btn-secondary">
                📊â JSON
              </button>
              <button onClick={exportToCSV} className="btn-secondary">
                📊ââ CSV
              </button>
              <button onClick={exportToExcel} className="btn-secondary">
                📊 Excel
              </button>
            </div>
          </div>

          {parseResults.map((result, idx) => (
            <div
              key={idx}
              className={`result-card ${result.status === 'success' ? 'success' : 'error'}`}
            >
              <div className="result-header">
                <h3>
                  <span>{getFileIcon(result.filename)}</span>
                  {result.filename}
                </h3>
                <span
                  className={`status-badge ${
                    result.status === 'success' ? 'success' : 'error'
                  }`}
                >
                  {result.status === 'success' ? '✓â Başarılı' : '✓â Hatalı'}
                </span>
              </div>

              {result.validation && (
                <div
                  className={`validation-status ${
                    !result.validation.is_valid ? 'invalid' : ''
                  }`}
                >
                  <strong>Validasyon:</strong>{' '}
                  {result.validation.is_valid ? '✓â Geçerli' : '✓â Hatalı'}
                  {!result.validation.is_valid && result.validation.errors.length > 0 && (
                    <ul className="validation-errors">
                      {result.validation.errors.map((err, i) => (
                        <li key={i}>{err}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}

              {result.mapped_data && result.mapped_data.data && (
                <div className="mapped-data">
                  <strong>📊Ş½ Eşleştirilmiş Veriler</strong>
                  <div className="data-grid">
                    {Object.entries(result.mapped_data.data).map(([key, value], i) => (
                      <div key={i} className="data-item">
                        <div className="data-item-label">{key}</div>
                        <div className="data-item-value">
                          {value !== null && value !== undefined ? String(value) : '-'}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <details>
                <summary>📊â Ham Veri</summary>
                <pre>{JSON.stringify(result.parsed_data, null, 2)}</pre>
              </details>
            </div>
          ))}
        </div>
      )}
      <TemplateDesigner
        isOpen={isTemplateDesignerOpen}
        fields={templateDesignerFields}
        activeFieldIndex={templateDesignerFieldIndex}
        onChangeActiveField={handleTemplateFieldChange}
        onClose={closeTemplateDesigner}
        onConfirm={applyTemplateSelection}
        initialPage={
          templateDesignerFieldIndex !== null
            ? schemaBuilder.fields[templateDesignerFieldIndex]?.layout?.page ?? 1
            : 1
        }
      />
    </div>
  )
}

export default App

















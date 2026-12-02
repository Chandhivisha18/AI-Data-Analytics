
const API_BASE_URL = "http://127.0.0.1:8000";

// =====================================================
// DATASET TYPES
// =====================================================

export interface Dataset {
  id: number;
  dataset_name: string;
  original_filename: string;
  file_type: string;
  row_count: number;
  column_count: number;
  uploaded_at: string;
}

export interface ChatVisualization {
  type: "table" | "bar" | "line" | "pie" | "area" | "scalar";
  question_id: number;
  question_name: string;
  token: string;
  metabase_url: string;
}

export interface DatasetPreview {
  dataset_id: number;
  dataset_name: string;
  columns: string[];
  preview_rows: Record<string, unknown>[];
  total_rows: number;
}

// =====================================================
// COMMON RESPONSE HANDLER
// =====================================================

async function handleResponse<T>(response: Response): Promise<T> {
  const contentType = response.headers.get("content-type");

  const data = contentType?.includes("application/json")
    ? await response.json()
    : null;

  if (!response.ok) {
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : `Request failed: ${response.status}`
    );
  }

  return data as T;
}

// =====================================================
// BACKEND HEALTH
// =====================================================

export async function checkBackendHealth() {
  const response = await fetch(`${API_BASE_URL}/health`);
  return handleResponse<Record<string, unknown>>(response);
}

// =====================================================
// DATASET UPLOAD
// =====================================================

export async function uploadDataset(file: File) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/datasets/upload`, {
    method: "POST",
    body: formData,
  });

  return handleResponse<{
    status: string;
    message: string;
    dataset?: Dataset;
  }>(response);
}

// =====================================================
// DATASET MANAGEMENT
// =====================================================

export async function getDatasets(): Promise<{
  total_datasets: number;
  datasets: Dataset[];
}> {
  const response = await fetch(`${API_BASE_URL}/datasets`);
  return handleResponse(response);
}

export async function getDataset(datasetId: number) {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}`
  );

  return handleResponse<Record<string, unknown>>(response);
}

export async function getDatasetPreview(
  datasetId: number
): Promise<DatasetPreview> {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}/preview`
  );

  return handleResponse(response);
}

export async function deleteDataset(datasetId: number) {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}`,
    { method: "DELETE" }
  );

  return handleResponse<Record<string, unknown>>(response);
}

// =====================================================
// DATASET PROFILE
// =====================================================

export interface ColumnProfile {
  column_name: string;
  data_type: string;
  total_values: number;
  missing_values: number;
  missing_percentage: number;
  unique_values: number;
  statistics: {
    minimum?: number | null;
    maximum?: number | null;
    mean?: number | null;
    median?: number | null;
    standard_deviation?: number | null;
    sum?: number | null;
    earliest_date?: string | null;
    latest_date?: string | null;
    top_values?: {
      value: string;
      count: number;
    }[];
  };
}

export interface DatasetProfile {
  dataset_summary: {
    total_rows: number;
    total_columns: number;
    total_cells: number;
    missing_cells: number;
    missing_percentage: number;
    duplicate_rows: number;
    memory_usage_bytes: number;
  };
  columns: ColumnProfile[];
}

export interface DatasetProfileResponse {
  status: string;
  dataset_id: number;
  dataset_name: string;
  original_filename: string;
  profile: DatasetProfile;
}

export async function getDatasetProfile(
  datasetId: number
): Promise<DatasetProfileResponse> {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}/profile`
  );

  return handleResponse(response);
}

// =====================================================
// DATA QUALITY ANALYSIS
// =====================================================

export interface MissingValueColumn {
  column_name: string;
  missing_values: number;
  missing_percentage: number;
}

export interface DuplicateAnalysis {
  total_rows: number;
  duplicate_rows: number;
  duplicate_percentage: number;
}

export interface ConstantColumn {
  column_name: string;
  unique_values: number;
}

export interface HighCardinalityColumn {
  column_name: string;
  unique_values: number;
  unique_ratio: number;
}

export interface ColumnNameWarning {
  column_name: string;
  issues: string[];
}

export interface QualityWarning {
  severity: string;
  category: string;
  column_name: string | null;
  message: string;
}

export interface DatasetQualityReport {
  summary: {
    total_rows: number;
    total_columns: number;
    columns_with_missing_values: number;
    duplicate_rows: number;
    constant_columns: number;
    high_cardinality_columns: number;
    column_name_warnings: number;
    total_warnings: number;
  };
  missing_values: MissingValueColumn[];
  duplicates: DuplicateAnalysis;
  constant_columns: ConstantColumn[];
  high_cardinality_columns: HighCardinalityColumn[];
  column_name_warnings: ColumnNameWarning[];
  warnings: QualityWarning[];
}

export interface DatasetQualityResponse {
  status: string;
  dataset_id: number;
  dataset_name: string;
  original_filename: string;
  quality_report: DatasetQualityReport;
}

export async function getDatasetQuality(
  datasetId: number
): Promise<DatasetQualityResponse> {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}/quality`
  );

  return handleResponse(response);
}

// =====================================================
// DATA CLEANING
// =====================================================

export type MissingStrategy =
  | "keep"
  | "drop_rows"
  | "fill_mean"
  | "fill_median"
  | "fill_mode"
  | "fill_value";

export interface DatasetCleaningRequest {
  missing_strategy: MissingStrategy;
  fill_value?: string | number | null;
  remove_duplicates: boolean;
  trim_whitespace: boolean;
}

export interface CleaningReport {
  before: {
    total_rows: number;
    total_columns: number;
    missing_values: number;
    duplicate_rows: number;
  };
  after: {
    total_rows: number;
    total_columns: number;
    missing_values: number;
    duplicate_rows: number;
  };
  changes: {
    rows_removed: number;
    missing_values_removed_or_filled: number;
  };
  skipped_columns: string[];
  operations: Record<string, unknown>[];
}

export interface CleaningPreviewResponse {
  status: string;
  message: string;
  dataset_id: number;
  dataset_name: string;
  cleaning_options: DatasetCleaningRequest;
  preview: {
    total_rows: number;
    total_columns: number;
    preview_rows: number;
    columns: string[];
    records: Record<string, unknown>[];
  };
  cleaning_report: CleaningReport;
}

export interface SaveCleanedDatasetResponse {
  status: string;
  message: string;
  original_dataset: {
    dataset_id: number;
    dataset_name: string;
  };
  cleaned_dataset: {
    dataset_id: number;
    dataset_name: string;
    original_filename: string;
    table_name: string;
    file_type: string;
    row_count: number;
    column_count: number;
  };
  cleaning_report: CleaningReport;
}

export async function previewDatasetCleaning(
  datasetId: number,
  cleaningOptions: DatasetCleaningRequest
): Promise<CleaningPreviewResponse> {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}/clean/preview`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cleaningOptions),
    }
  );

  return handleResponse(response);
}

export async function saveCleanedDataset(
  datasetId: number,
  cleaningOptions: DatasetCleaningRequest
): Promise<SaveCleanedDatasetResponse> {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}/clean/save`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cleaningOptions),
    }
  );

  return handleResponse(response);
}

// =====================================================
// AI ANALYTICS CHATBOT
// =====================================================

export interface ChatRequest {
  dataset_id: number;
  message: string;
}

export interface ChatResponse {
  status: string;
  model: string;
  response: string;
  generated_sql: string;
  columns: string[];
  rows: Record<string, unknown>[];
  row_count: number;

  // Metabase visualization details
  visualization?: ChatVisualization | null;

  // Visualization creation error, if any
  visualization_error?: string | null;
}

export async function sendChatMessage(
  request: ChatRequest
): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });

  return handleResponse<ChatResponse>(response);
}

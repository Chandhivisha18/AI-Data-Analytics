
const API_BASE_URL = "http://127.0.0.1:8000";

// Dataset types
export interface Dataset {
  id: number;
  dataset_name: string;
  original_filename: string;
  file_type: string;
  row_count: number;
  column_count: number;
  uploaded_at: string;
}

export interface DatasetPreview {
  dataset_id: number;
  dataset_name: string;
  columns: string[];
  preview_rows: Record<string, unknown>[];
  total_rows: number;
}

// Common API response handler
async function handleResponse(response: Response) {
  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || `Request failed: ${response.status}`
    );
  }

  return data;
}

// Check backend health
export async function checkBackendHealth() {
  const response = await fetch(`${API_BASE_URL}/health`);
  return handleResponse(response);
}

// Upload dataset
export async function uploadDataset(file: File) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/datasets/upload`, {
    method: "POST",
    body: formData,
  });

  return handleResponse(response);
}

// Retrieve all datasets
export async function getDatasets(): Promise<{
  total_datasets: number;
  datasets: Dataset[];
}> {
  const response = await fetch(`${API_BASE_URL}/datasets`);

  return handleResponse(response);
}

// Retrieve individual dataset
export async function getDataset(datasetId: number) {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}`
  );

  return handleResponse(response);
}

// Preview dataset records
export async function getDatasetPreview(
  datasetId: number
): Promise<DatasetPreview> {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}/preview`
  );

  return handleResponse(response);
}

// Delete dataset
export async function deleteDataset(datasetId: number) {
  const response = await fetch(
    `${API_BASE_URL}/datasets/${datasetId}`,
    {
      method: "DELETE",
    }
  );

  return handleResponse(response);
}

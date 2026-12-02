
import React, { useEffect, useRef, useState } from "react";
import "./App.css";

import {
  checkBackendHealth,
  uploadDataset,
  getDatasets,
  getDatasetPreview,
  getDatasetProfile,
  getDatasetQuality,
  deleteDataset,
  previewDatasetCleaning,
  saveCleanedDataset,
  type Dataset,
  type DatasetPreview,
  type DatasetProfileResponse,
  type ColumnProfile,
  type DatasetQualityResponse,
  type DatasetCleaningRequest,
  type CleaningPreviewResponse,
} from "./services/api";

import Chatbot from "./components/Chatbot";

type Page = "upload" | "datasets" | "cleaning" | "assistant";

function App() {
  // ==========================================
  // PAGE NAVIGATION
  // ==========================================

  const [activePage, setActivePage] = useState<Page>("upload");

  const pageDetails: Record<
    Page,
    { title: string; description: string }
  > = {
    upload: {
      title: "Upload Dataset",
      description:
        "Import CSV and Excel datasets into your analytics workspace.",
    },
    datasets: {
      title: "Uploaded Datasets",
      description:
        "View, preview, profile, analyze, and manage your datasets.",
    },
    cleaning: {
      title: "Data Cleaning",
      description:
        "Clean datasets and save cleaned copies without modifying originals.",
    },
    assistant: {
      title: "AI Data Analytics Assistant",
      description:
        "Ask questions and explore insights using natural language.",
    },
  };

  // ==========================================
  // GENERAL STATE
  // ==========================================

  const [backendStatus, setBackendStatus] = useState("Checking...");
  const [datasets, setDatasets] = useState<Dataset[]>([]);

  const [selectedDataset, setSelectedDataset] = useState<number | null>(
    null
  );

  const [preview, setPreview] = useState<DatasetPreview | null>(null);
  const [profile, setProfile] =
    useState<DatasetProfileResponse | null>(null);
  const [quality, setQuality] =
    useState<DatasetQualityResponse | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [uploading, setUploading] = useState(false);
  const [loadingDatasets, setLoadingDatasets] = useState(false);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [loadingProfile, setLoadingProfile] = useState(false);
  const [loadingQuality, setLoadingQuality] = useState(false);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const fileInputRef = useRef<HTMLInputElement>(null);

  // ==========================================
  // DATA CLEANING STATE
  // ==========================================

  const [missingStrategy, setMissingStrategy] =
    useState<DatasetCleaningRequest["missing_strategy"]>("keep");

  const [fillValue, setFillValue] = useState("");
  const [removeDuplicates, setRemoveDuplicates] = useState(false);
  const [trimWhitespace, setTrimWhitespace] = useState(false);

  const [cleaningPreview, setCleaningPreview] =
    useState<CleaningPreviewResponse | null>(null);

  const [loadingCleaning, setLoadingCleaning] = useState(false);
  const [savingCleanedDataset, setSavingCleanedDataset] =
    useState(false);

  // ==========================================
  // BACKEND CONNECTION
  // ==========================================

  async function checkConnection() {
    try {
      await checkBackendHealth();
      setBackendStatus("Connected");
    } catch {
      setBackendStatus("Disconnected");
    }
  }

  // ==========================================
  // LOAD DATASETS
  // ==========================================

  async function loadDatasets() {
    setLoadingDatasets(true);
    setError("");

    try {
      const result = await getDatasets();
      setDatasets(result.datasets);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load datasets."
      );
    } finally {
      setLoadingDatasets(false);
    }
  }

  useEffect(() => {
    checkConnection();
    loadDatasets();
  }, []);

  // ==========================================
  // PAGE NAVIGATION HANDLER
  // ==========================================

  function navigateToPage(page: Page) {
    setActivePage(page);
    setError("");
    setMessage("");
  }

  // ==========================================
  // FILE SELECTION
  // ==========================================

  function handleFileChange(
    event: React.ChangeEvent<HTMLInputElement>
  ) {
    const file = event.target.files?.[0] || null;

    setSelectedFile(file);
    setMessage("");
    setError("");
  }

  // ==========================================
  // UPLOAD DATASET
  // ==========================================

  async function handleUpload() {
    if (!selectedFile) {
      setError("Please select a CSV or Excel file first.");
      return;
    }

    setUploading(true);
    setMessage("");
    setError("");

    try {
      const result = await uploadDataset(selectedFile);

      setMessage(
        result.message || "Dataset uploaded successfully."
      );

      setSelectedFile(null);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }

      await loadDatasets();

      // Stay on Upload Dataset page after uploading.
      // The uploaded dataset can be viewed from Uploaded Datasets.
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Dataset upload failed."
      );
    } finally {
      setUploading(false);
    }
  }

  // ==========================================
  // CLEAR DATASET VIEWS
  // ==========================================

  function clearDatasetViews() {
    setPreview(null);
    setProfile(null);
    setQuality(null);
    setCleaningPreview(null);

    setLoadingPreview(false);
    setLoadingProfile(false);
    setLoadingQuality(false);
    setLoadingCleaning(false);
  }

  // ==========================================
  // DATASET PREVIEW
  // ==========================================

  async function handlePreview(datasetId: number) {
    setSelectedDataset(datasetId);
    clearDatasetViews();

    setLoadingPreview(true);
    setError("");
    setMessage("");

    try {
      const result = await getDatasetPreview(datasetId);
      setPreview(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to preview dataset."
      );
    } finally {
      setLoadingPreview(false);
    }
  }

  // ==========================================
  // DATASET PROFILE
  // ==========================================

  async function handleProfile(datasetId: number) {
    setSelectedDataset(datasetId);
    clearDatasetViews();

    setLoadingProfile(true);
    setError("");
    setMessage("");

    try {
      const result = await getDatasetProfile(datasetId);
      setProfile(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to generate dataset profile."
      );
    } finally {
      setLoadingProfile(false);
    }
  }

  // ==========================================
  // DATA QUALITY
  // ==========================================

  async function handleQuality(datasetId: number) {
    setSelectedDataset(datasetId);
    clearDatasetViews();

    setLoadingQuality(true);
    setError("");
    setMessage("");

    try {
      const result = await getDatasetQuality(datasetId);
      setQuality(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to generate data quality report."
      );
    } finally {
      setLoadingQuality(false);
    }
  }

  // ==========================================
  // CLOSE DATASET VIEW
  // ==========================================

  function closeDatasetView() {
    setSelectedDataset(null);
    clearDatasetViews();
    setError("");
    setMessage("");
  }

  // ==========================================
  // DELETE DATASET
  // ==========================================

  async function handleDelete(datasetId: number) {
    const confirmed = window.confirm(
      "Are you sure you want to permanently delete this dataset?"
    );

    if (!confirmed) return;

    setError("");
    setMessage("");

    try {
      await deleteDataset(datasetId);

      setMessage("Dataset deleted successfully.");

      if (selectedDataset === datasetId) {
        closeDatasetView();
      }

      await loadDatasets();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to delete dataset."
      );
    }
  }

  // ==========================================
  // DATA CLEANING OPTIONS
  // ==========================================

  function getCleaningOptions(): DatasetCleaningRequest {
    return {
      missing_strategy: missingStrategy,
      fill_value:
        missingStrategy === "fill_value"
          ? fillValue
          : null,
      remove_duplicates: removeDuplicates,
      trim_whitespace: trimWhitespace,
    };
  }

  // ==========================================
  // CLEANING PREVIEW
  // ==========================================

  async function handleCleaningPreview() {
    if (selectedDataset === null) {
      setError("Please select a dataset first.");
      return;
    }

    if (
      missingStrategy === "fill_value" &&
      fillValue.trim() === ""
    ) {
      setError("Please enter a value for missing data.");
      return;
    }

    setLoadingCleaning(true);
    setCleaningPreview(null);
    setError("");
    setMessage("");

    try {
      const result = await previewDatasetCleaning(
        selectedDataset,
        getCleaningOptions()
      );

      setCleaningPreview(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to generate cleaning preview."
      );
    } finally {
      setLoadingCleaning(false);
    }
  }

  // ==========================================
  // SAVE CLEANED DATASET
  // ==========================================

  async function handleSaveCleanedDataset() {
    if (selectedDataset === null || !cleaningPreview) {
      setError("Generate a cleaning preview first.");
      return;
    }

    const confirmed = window.confirm(
      "Save the cleaned data as a new dataset? The original dataset will remain unchanged."
    );

    if (!confirmed) return;

    setSavingCleanedDataset(true);
    setError("");
    setMessage("");

    try {
      const result = await saveCleanedDataset(
        selectedDataset,
        getCleaningOptions()
      );

      const newDatasetId =
        result.cleaned_dataset.dataset_id;

      setMessage(
        `Cleaned dataset "${result.cleaned_dataset.dataset_name}" saved successfully. New dataset ID: ${newDatasetId}`
      );

      setCleaningPreview(null);

      await loadDatasets();

      // Stay on the Cleaning page after saving.
      // The new dataset can be inspected from Uploaded Datasets.
      setSelectedDataset(newDatasetId);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to save cleaned dataset."
      );
    } finally {
      setSavingCleanedDataset(false);
    }
  }

  // ==========================================
  // COLUMN STATISTICS
  // ==========================================

  function renderColumnStatistics(column: ColumnProfile) {
    const stats = column.statistics;

    if (
      column.data_type === "integer" ||
      column.data_type === "numeric"
    ) {
      return (
        <div className="column-statistics">
          <div className="stat-item">
            <span>Minimum</span>
            <strong>{stats.minimum ?? "—"}</strong>
          </div>

          <div className="stat-item">
            <span>Maximum</span>
            <strong>{stats.maximum ?? "—"}</strong>
          </div>

          <div className="stat-item">
            <span>Mean</span>
            <strong>{stats.mean ?? "—"}</strong>
          </div>

          <div className="stat-item">
            <span>Median</span>
            <strong>{stats.median ?? "—"}</strong>
          </div>

          <div className="stat-item">
            <span>Sum</span>
            <strong>{stats.sum ?? "—"}</strong>
          </div>

          <div className="stat-item">
            <span>Standard Deviation</span>
            <strong>
              {stats.standard_deviation ?? "—"}
            </strong>
          </div>
        </div>
      );
    }

    if (column.data_type === "categorical") {
      return (
        <div className="column-statistics">
          <div className="stat-item">
            <span>Unique Values</span>
            <strong>{column.unique_values}</strong>
          </div>

          {stats.top_values &&
            stats.top_values.length > 0 && (
              <div className="frequency-section">
                <h4>Top Values</h4>

                {stats.top_values.map((item, index) => (
                  <div
                    className="frequency-row"
                    key={index}
                  >
                    <span>{item.value}</span>
                    <strong>{item.count}</strong>
                  </div>
                ))}
              </div>
            )}
        </div>
      );
    }

    if (column.data_type === "datetime") {
      return (
        <div className="column-statistics">
          <div className="stat-item">
            <span>Earliest Date</span>
            <strong>{stats.earliest_date ?? "—"}</strong>
          </div>

          <div className="stat-item">
            <span>Latest Date</span>
            <strong>{stats.latest_date ?? "—"}</strong>
          </div>
        </div>
      );
    }

    return (
      <div className="column-statistics">
        <div className="stat-item">
          <span>Unique Values</span>
          <strong>{column.unique_values}</strong>
        </div>
      </div>
    );
  }

  // ==========================================
  // RENDER
  // ==========================================

  return (
    <div className="app-container">
      {/* ======================================
          SIDEBAR
      ====================================== */}

      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">AI</div>

          <div>
            <h2>Data Analytics</h2>
            <p>Intelligent insights</p>
          </div>
        </div>

        <nav className="sidebar-nav">
          <button
            type="button"
            className={`nav-item ${
              activePage === "upload" ? "active" : ""
            }`}
            onClick={() => navigateToPage("upload")}
          >
            <span>↑</span>
            Upload Dataset
          </button>

          <button
            type="button"
            className={`nav-item ${
              activePage === "datasets" ? "active" : ""
            }`}
            onClick={() => navigateToPage("datasets")}
          >
            <span>▦</span>
            Uploaded Datasets
          </button>

          <button
            type="button"
            className={`nav-item ${
              activePage === "cleaning" ? "active" : ""
            }`}
            onClick={() => navigateToPage("cleaning")}
          >
            <span>⚙</span>
            Data Cleaning
          </button>

          <button
            type="button"
            className={`nav-item ${
              activePage === "assistant" ? "active" : ""
            }`}
            onClick={() => navigateToPage("assistant")}
          >
            <span>✦</span>
            AI Analytics Assistant
          </button>
        </nav>

        <div className="sidebar-footer">
          <span className="status-dot"></span>
          <span>Analytics Workspace</span>
        </div>
      </aside>

      {/* ======================================
          MAIN CONTENT
      ====================================== */}

      <main className="main-content">
        {/* TOPBAR */}

        <header className="topbar">
          <div>
            <h1>{pageDetails[activePage].title}</h1>
            <p>{pageDetails[activePage].description}</p>
          </div>

          <div
            className={`backend-status ${
              backendStatus === "Connected"
                ? "online"
                : "offline"
            }`}
          >
            <span className="status-dot"></span>
            Backend: {backendStatus}
          </div>
        </header>

        {/* GLOBAL MESSAGES */}

        {message && (
          <div className="success-message">
            {message}
          </div>
        )}

        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        {/* ======================================
            PAGE 1: UPLOAD DATASET
        ====================================== */}

        {activePage === "upload" && (
          <section className="content-section">
            <div className="section-heading">
              <div>
                <h2>Upload Dataset</h2>
                <p>
                  Import your CSV or Excel files into PostgreSQL.
                </p>
              </div>
            </div>

            <div className="upload-card">
              <div className="upload-icon">↑</div>

              <h3>Select a dataset file</h3>

              <p>
                Supported formats: CSV and XLSX · Maximum size: 25 MB
              </p>

              <input
                ref={fileInputRef}
                type="file"
                accept=".csv,.xlsx"
                onChange={handleFileChange}
              />

              {selectedFile && (
                <div className="selected-file">
                  <span>📄</span>
                  <span>{selectedFile.name}</span>

                  <button
                    type="button"
                    className="text-button"
                    onClick={() => {
                      setSelectedFile(null);

                      if (fileInputRef.current) {
                        fileInputRef.current.value = "";
                      }
                    }}
                  >
                    Remove
                  </button>
                </div>
              )}

              <button
                type="button"
                className="primary-button"
                onClick={handleUpload}
                disabled={!selectedFile || uploading}
              >
                {uploading
                  ? "Uploading..."
                  : "Upload Dataset"}
              </button>
            </div>
          </section>
        )}

        {/* ======================================
            PAGE 2: UPLOADED DATASETS
        ====================================== */}

        {activePage === "datasets" && (
          <>
            <section className="content-section">
              <div className="section-heading">
                <div>
                  <h2>Uploaded Datasets</h2>
                  <p>
                    {datasets.length} dataset(s) available
                  </p>
                </div>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={loadDatasets}
                  disabled={loadingDatasets}
                >
                  {loadingDatasets
                    ? "Refreshing..."
                    : "↻ Refresh"}
                </button>
              </div>

              <div className="dataset-card">
                {loadingDatasets ? (
                  <p className="empty-state">
                    Loading datasets...
                  </p>
                ) : datasets.length === 0 ? (
                  <p className="empty-state">
                    No datasets uploaded yet. Go to Upload Dataset
                    to upload your first dataset.
                  </p>
                ) : (
                  <div className="table-wrapper">
                    <table>
                      <thead>
                        <tr>
                          <th>Dataset Name</th>
                          <th>File Type</th>
                          <th>Rows</th>
                          <th>Columns</th>
                          <th>Uploaded</th>
                          <th>Actions</th>
                        </tr>
                      </thead>

                      <tbody>
                        {datasets.map((dataset) => (
                          <tr key={dataset.id}>
                            <td>
                              <strong>
                                {dataset.dataset_name}
                              </strong>
                              <small>
                                {dataset.original_filename}
                              </small>
                            </td>

                            <td>
                              <span className="file-badge">
                                {dataset.file_type.toUpperCase()}
                              </span>
                            </td>

                            <td>
                              {dataset.row_count.toLocaleString()}
                            </td>

                            <td>{dataset.column_count}</td>

                            <td>
                              {new Date(
                                dataset.uploaded_at
                              ).toLocaleDateString()}
                            </td>

                            <td>
                              <div className="action-buttons">
                                <button
                                  type="button"
                                  className="view-button"
                                  onClick={() =>
                                    handlePreview(dataset.id)
                                  }
                                >
                                  Preview
                                </button>

                                <button
                                  type="button"
                                  className="profile-button"
                                  onClick={() =>
                                    handleProfile(dataset.id)
                                  }
                                >
                                  Profile
                                </button>

                                <button
                                  type="button"
                                  className="quality-button"
                                  onClick={() =>
                                    handleQuality(dataset.id)
                                  }
                                >
                                  Data Quality
                                </button>

                                <button
                                  type="button"
                                  className="delete-button"
                                  onClick={() =>
                                    handleDelete(dataset.id)
                                  }
                                >
                                  Delete
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </section>

            {/* DATASET PREVIEW */}

            {selectedDataset !== null &&
              !profile &&
              !quality && (
                <section className="content-section">
                  <div className="section-heading">
                    <div>
                      <h2>Dataset Preview</h2>
                      <p>
                        {preview?.dataset_name ||
                          "Loading dataset preview..."}
                      </p>
                    </div>

                    <button
                      type="button"
                      className="secondary-button"
                      onClick={closeDatasetView}
                    >
                      Close Preview
                    </button>
                  </div>

                  <div className="dataset-card">
                    {loadingPreview ? (
                      <p className="empty-state">
                        Loading preview...
                      </p>
                    ) : preview ? (
                      <>
                        <p className="preview-summary">
                          Showing up to 10 records out of{" "}
                          {preview.total_rows.toLocaleString()} total
                          rows.
                        </p>

                        {preview.preview_rows.length === 0 ? (
                          <p className="empty-state">
                            No records available.
                          </p>
                        ) : (
                          <div className="table-wrapper">
                            <table>
                              <thead>
                                <tr>
                                  {preview.columns.map((column) => (
                                    <th key={column}>{column}</th>
                                  ))}
                                </tr>
                              </thead>

                              <tbody>
                                {preview.preview_rows.map(
                                  (row, index) => (
                                    <tr key={index}>
                                      {preview.columns.map(
                                        (column) => (
                                          <td key={column}>
                                            {row[column] === null ||
                                            row[column] === undefined
                                              ? "—"
                                              : String(row[column])}
                                          </td>
                                        )
                                      )}
                                    </tr>
                                  )
                                )}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </>
                    ) : null}
                  </div>
                </section>
              )}

            {/* DATASET PROFILE */}

            {profile && (
              <section className="content-section profile-section">
                <div className="section-heading">
                  <div>
                    <h2>Dataset Profile</h2>
                    <p>
                      {profile.dataset_name} ·{" "}
                      {profile.original_filename}
                    </p>
                  </div>

                  <button
                    type="button"
                    className="secondary-button"
                    onClick={closeDatasetView}
                  >
                    Close Profile
                  </button>
                </div>

                <div className="profile-summary-grid">
                  <div className="profile-summary-card">
                    <span>Total Rows</span>
                    <strong>
                      {profile.profile.dataset_summary.total_rows.toLocaleString()}
                    </strong>
                  </div>

                  <div className="profile-summary-card">
                    <span>Total Columns</span>
                    <strong>
                      {profile.profile.dataset_summary.total_columns}
                    </strong>
                  </div>

                  <div className="profile-summary-card">
                    <span>Missing Cells</span>
                    <strong>
                      {profile.profile.dataset_summary.missing_cells.toLocaleString()}
                    </strong>
                    <small>
                      {profile.profile.dataset_summary.missing_percentage}%
                      missing
                    </small>
                  </div>

                  <div className="profile-summary-card">
                    <span>Duplicate Rows</span>
                    <strong>
                      {profile.profile.dataset_summary.duplicate_rows.toLocaleString()}
                    </strong>
                  </div>
                </div>

                <div className="dataset-card profile-overview">
                  <h3>Dataset Overview</h3>

                  <div className="overview-grid">
                    <div>
                      <span>Total Cells</span>
                      <strong>
                        {profile.profile.dataset_summary.total_cells.toLocaleString()}
                      </strong>
                    </div>

                    <div>
                      <span>Memory Usage</span>
                      <strong>
                        {(
                          profile.profile.dataset_summary.memory_usage_bytes /
                          1024
                        ).toFixed(2)} KB
                      </strong>
                    </div>
                  </div>
                </div>

                <div className="profile-columns-section">
                  <div className="section-heading">
                    <div>
                      <h2>Column Analysis</h2>
                      <p>
                        Statistical information for each of the{" "}
                        {profile.profile.columns.length} columns.
                      </p>
                    </div>
                  </div>

                  <div className="column-profile-grid">
                    {profile.profile.columns.map((column) => (
                      <div
                        className="column-profile-card"
                        key={column.column_name}
                      >
                        <div className="column-profile-header">
                          <div>
                            <h3>{column.column_name}</h3>
                            <span className="column-type-badge">
                              {column.data_type}
                            </span>
                          </div>

                          <div className="column-unique">
                            <strong>
                              {column.unique_values}
                            </strong>
                            <span>Unique</span>
                          </div>
                        </div>

                        <div className="column-quality">
                          <div>
                            <span>Total Values</span>
                            <strong>{column.total_values}</strong>
                          </div>

                          <div>
                            <span>Missing Values</span>
                            <strong>{column.missing_values}</strong>
                          </div>

                          <div>
                            <span>Missing %</span>
                            <strong>
                              {column.missing_percentage}%
                            </strong>
                          </div>
                        </div>

                        <div className="column-statistics-section">
                          <h4>Statistics</h4>
                          {renderColumnStatistics(column)}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </section>
            )}

            {/* DATA QUALITY REPORT */}

            {quality && (
              <section className="content-section quality-section">
                <div className="section-heading">
                  <div>
                    <h2>Data Quality Analysis</h2>
                    <p>
                      {quality.dataset_name} ·{" "}
                      {quality.original_filename}
                    </p>
                  </div>

                  <button
                    type="button"
                    className="secondary-button"
                    onClick={closeDatasetView}
                  >
                    Close Report
                  </button>
                </div>

                <div className="quality-summary-grid">
                  <div className="quality-summary-card">
                    <span>Total Rows</span>
                    <strong>
                      {quality.quality_report.summary.total_rows.toLocaleString()}
                    </strong>
                  </div>

                  <div className="quality-summary-card">
                    <span>Total Columns</span>
                    <strong>
                      {quality.quality_report.summary.total_columns}
                    </strong>
                  </div>

                  <div className="quality-summary-card">
                    <span>Columns with Missing Values</span>
                    <strong>
                      {quality.quality_report.summary.columns_with_missing_values}
                    </strong>
                  </div>

                  <div className="quality-summary-card">
                    <span>Duplicate Rows</span>
                    <strong>
                      {quality.quality_report.summary.duplicate_rows}
                    </strong>
                  </div>

                  <div className="quality-summary-card">
                    <span>Constant Columns</span>
                    <strong>
                      {quality.quality_report.summary.constant_columns}
                    </strong>
                  </div>

                  <div className="quality-summary-card">
                    <span>High Cardinality Columns</span>
                    <strong>
                      {quality.quality_report.summary.high_cardinality_columns}
                    </strong>
                  </div>

                  <div className="quality-summary-card">
                    <span>Column Name Warnings</span>
                    <strong>
                      {quality.quality_report.summary.column_name_warnings}
                    </strong>
                  </div>

                  <div className="quality-summary-card">
                    <span>Total Warnings</span>
                    <strong>
                      {quality.quality_report.summary.total_warnings}
                    </strong>
                  </div>
                </div>

                <div className="dataset-card quality-status-card">
                  <h3>Quality Overview</h3>

                  {quality.quality_report.summary.total_warnings ===
                  0 ? (
                    <div className="quality-status success">
                      <span className="quality-status-icon">✓</span>
                      <div>
                        <strong>
                          No quality warnings detected
                        </strong>
                        <p>
                          The dataset passed all currently implemented
                          data-quality checks.
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="quality-status warning">
                      <span className="quality-status-icon">!</span>
                      <div>
                        <strong>
                          {quality.quality_report.summary.total_warnings}{" "}
                          quality warning(s) detected
                        </strong>
                        <p>
                          Review the findings below before using this
                          dataset for analysis.
                        </p>
                      </div>
                    </div>
                  )}
                </div>

                {/* Missing Values */}

                <div className="dataset-card quality-detail-card">
                  <div className="section-heading">
                    <div>
                      <h3>Missing Values Analysis</h3>
                      <p>
                        Missing-value distribution across dataset columns.
                      </p>
                    </div>
                  </div>

                  <div className="table-wrapper">
                    <table>
                      <thead>
                        <tr>
                          <th>Column Name</th>
                          <th>Total Missing Values</th>
                          <th>Missing Percentage</th>
                          <th>Status</th>
                        </tr>
                      </thead>

                      <tbody>
                        {quality.quality_report.missing_values.map(
                          (item) => (
                            <tr key={item.column_name}>
                              <td>
                                <strong>{item.column_name}</strong>
                              </td>
                              <td>{item.missing_values}</td>
                              <td>{item.missing_percentage}%</td>
                              <td>
                                {item.missing_values === 0 ? (
                                  <span className="quality-tag success">
                                    Complete
                                  </span>
                                ) : (
                                  <span className="quality-tag warning">
                                    Missing Data
                                  </span>
                                )}
                              </td>
                            </tr>
                          )
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Duplicate Analysis */}

                <div className="dataset-card quality-detail-card">
                  <h3>Duplicate Record Analysis</h3>

                  <div className="quality-metric-grid">
                    <div>
                      <span>Total Records</span>
                      <strong>
                        {quality.quality_report.duplicates.total_rows}
                      </strong>
                    </div>

                    <div>
                      <span>Duplicate Records</span>
                      <strong>
                        {quality.quality_report.duplicates.duplicate_rows}
                      </strong>
                    </div>

                    <div>
                      <span>Duplicate Percentage</span>
                      <strong>
                        {quality.quality_report.duplicates.duplicate_percentage}%
                      </strong>
                    </div>
                  </div>
                </div>

                {/* Constant Columns */}

                <div className="dataset-card quality-detail-card">
                  <h3>Constant Columns</h3>
                  <p>
                    Columns containing only one distinct value.
                  </p>

                  {quality.quality_report.constant_columns.length ===
                  0 ? (
                    <p className="quality-empty">
                      No constant columns detected.
                    </p>
                  ) : (
                    <div className="quality-list">
                      {quality.quality_report.constant_columns.map(
                        (item) => (
                          <div
                            className="quality-list-item"
                            key={item.column_name}
                          >
                            <strong>{item.column_name}</strong>
                            <span>
                              {item.unique_values} unique values
                            </span>
                          </div>
                        )
                      )}
                    </div>
                  )}
                </div>

                {/* High Cardinality */}

                <div className="dataset-card quality-detail-card">
                  <h3>High Cardinality Columns</h3>
                  <p>
                    Categorical columns with unusually many distinct
                    values.
                  </p>

                  {quality.quality_report.high_cardinality_columns
                    .length === 0 ? (
                    <p className="quality-empty">
                      No high-cardinality columns detected.
                    </p>
                  ) : (
                    <div className="quality-list">
                      {quality.quality_report.high_cardinality_columns.map(
                        (item) => (
                          <div
                            className="quality-list-item"
                            key={item.column_name}
                          >
                            <strong>{item.column_name}</strong>
                            <span>
                              {item.unique_values} unique values ·{" "}
                              {(item.unique_ratio * 100).toFixed(2)}%
                            </span>
                          </div>
                        )
                      )}
                    </div>
                  )}
                </div>

                {/* Column Name Warnings */}

                <div className="dataset-card quality-detail-card">
                  <h3>Column Name Validation</h3>

                  {quality.quality_report.column_name_warnings
                    .length === 0 ? (
                    <p className="quality-empty">
                      No non-standard column names detected.
                    </p>
                  ) : (
                    <div className="quality-list">
                      {quality.quality_report.column_name_warnings.map(
                        (item, index) => (
                          <div
                            className="quality-list-item"
                            key={`${item.column_name}-${index}`}
                          >
                            <strong>
                              {item.column_name || "(empty name)"}
                            </strong>
                            <span>{item.issues.join(", ")}</span>
                          </div>
                        )
                      )}
                    </div>
                  )}
                </div>

                {/* Quality Warnings */}

                <div className="dataset-card quality-detail-card">
                  <h3>Quality Warnings</h3>

                  {quality.quality_report.warnings.length === 0 ? (
                    <p className="quality-empty">
                      No warnings to display.
                    </p>
                  ) : (
                    <div className="quality-warning-list">
                      {quality.quality_report.warnings.map(
                        (item, index) => (
                          <div
                            className={`quality-warning-item ${item.severity}`}
                            key={`${item.category}-${item.column_name}-${index}`}
                          >
                            <div className="quality-warning-header">
                              <strong>
                                {item.column_name || item.category}
                              </strong>

                              <span
                                className={`quality-tag ${item.severity}`}
                              >
                                {item.severity}
                              </span>
                            </div>

                            <p>{item.message}</p>

                            <small>
                              Category:{" "}
                              {item.category.replace(/_/g, " ")}
                            </small>
                          </div>
                        )
                      )}
                    </div>
                  )}
                </div>
              </section>
            )}

            {/* DATASET VIEW LOADING */}

            {selectedDataset !== null &&
              (loadingPreview ||
                loadingProfile ||
                loadingQuality) && (
                <section className="content-section">
                  <div className="dataset-card">
                    <p className="empty-state">
                      {loadingPreview
                        ? "Loading dataset preview..."
                        : loadingProfile
                          ? "Generating dataset profile. Please wait..."
                          : "Analyzing dataset quality. Please wait..."}
                    </p>
                  </div>
                </section>
              )}
          </>
        )}

        {/* ======================================
            PAGE 3: DATA CLEANING
        ====================================== */}

        {activePage === "cleaning" && (
          <section className="content-section">
            <div className="section-heading">
              <div>
                <h2>Data Cleaning</h2>
                <p>
                  Clean your selected dataset and save the result
                  separately.
                </p>
              </div>
            </div>

            <div className="dataset-card cleaning-card">
              <div className="cleaning-form">
                <div className="form-group">
                  <label htmlFor="cleaning-dataset">
                    Select Dataset
                  </label>

                  <select
                    id="cleaning-dataset"
                    value={selectedDataset ?? ""}
                    onChange={(event) => {
                      const id = Number(event.target.value);

                      setSelectedDataset(id || null);

                      setPreview(null);
                      setProfile(null);
                      setQuality(null);
                      setCleaningPreview(null);

                      setError("");
                      setMessage("");
                    }}
                  >
                    <option value="">Choose a dataset</option>

                    {datasets.map((dataset) => (
                      <option
                        key={dataset.id}
                        value={dataset.id}
                      >
                        {dataset.dataset_name} (ID: {dataset.id})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="missing-strategy">
                    Missing Value Strategy
                  </label>

                  <select
                    id="missing-strategy"
                    value={missingStrategy}
                    onChange={(event) => {
                      setMissingStrategy(
                        event.target
                          .value as DatasetCleaningRequest["missing_strategy"]
                      );
                      setCleaningPreview(null);
                    }}
                  >
                    <option value="keep">
                      Keep Missing Values
                    </option>
                    <option value="drop_rows">
                      Drop Rows
                    </option>
                    <option value="fill_mean">
                      Fill with Mean
                    </option>
                    <option value="fill_median">
                      Fill with Median
                    </option>
                    <option value="fill_mode">
                      Fill with Mode
                    </option>
                    <option value="fill_value">
                      Fill with Custom Value
                    </option>
                  </select>
                </div>

                {missingStrategy === "fill_value" && (
                  <div className="form-group">
                    <label htmlFor="fill-value">
                      Custom Fill Value
                    </label>

                    <input
                      id="fill-value"
                      type="text"
                      value={fillValue}
                      onChange={(event) => {
                        setFillValue(event.target.value);
                        setCleaningPreview(null);
                      }}
                      placeholder="Enter replacement value"
                    />
                  </div>
                )}

                <div className="cleaning-options">
                  <label className="cleaning-checkbox">
                    <input
                      type="checkbox"
                      checked={removeDuplicates}
                      onChange={(event) => {
                        setRemoveDuplicates(event.target.checked);
                        setCleaningPreview(null);
                      }}
                    />
                    <span>Remove Duplicate Rows</span>
                  </label>

                  <label className="cleaning-checkbox">
                    <input
                      type="checkbox"
                      checked={trimWhitespace}
                      onChange={(event) => {
                        setTrimWhitespace(event.target.checked);
                        setCleaningPreview(null);
                      }}
                    />
                    <span>Trim Whitespace</span>
                  </label>
                </div>

                <button
                  type="button"
                  className="primary-button"
                  onClick={handleCleaningPreview}
                  disabled={
                    selectedDataset === null ||
                    loadingCleaning ||
                    savingCleanedDataset
                  }
                >
                  {loadingCleaning
                    ? "Generating Preview..."
                    : "Preview Cleaning"}
                </button>
              </div>
            </div>

            {loadingCleaning && (
              <div className="dataset-card">
                <p className="empty-state">
                  Applying cleaning operations...
                </p>
              </div>
            )}

            {cleaningPreview && (
              <>
                <div className="section-heading">
                  <div>
                    <h2>Cleaning Results</h2>
                    <p>{cleaningPreview.dataset_name}</p>
                  </div>
                </div>

                <div className="profile-summary-grid">
                  <div className="profile-summary-card">
                    <span>Rows Before</span>
                    <strong>
                      {cleaningPreview.cleaning_report.before.total_rows}
                    </strong>
                  </div>

                  <div className="profile-summary-card">
                    <span>Rows After</span>
                    <strong>
                      {cleaningPreview.cleaning_report.after.total_rows}
                    </strong>
                  </div>

                  <div className="profile-summary-card">
                    <span>Missing Before</span>
                    <strong>
                      {cleaningPreview.cleaning_report.before.missing_values}
                    </strong>
                  </div>

                  <div className="profile-summary-card">
                    <span>Missing After</span>
                    <strong>
                      {cleaningPreview.cleaning_report.after.missing_values}
                    </strong>
                  </div>

                  <div className="profile-summary-card">
                    <span>Duplicates Before</span>
                    <strong>
                      {cleaningPreview.cleaning_report.before.duplicate_rows}
                    </strong>
                  </div>

                  <div className="profile-summary-card">
                    <span>Duplicates After</span>
                    <strong>
                      {cleaningPreview.cleaning_report.after.duplicate_rows}
                    </strong>
                  </div>
                </div>

                <div className="dataset-card quality-detail-card">
                  <h3>Cleaning Operations</h3>

                  {cleaningPreview.cleaning_report.operations.map(
                    (operation, index) => (
                      <div
                        className="quality-list-item"
                        key={index}
                      >
                        <strong>
                          {String(operation.operation).replace(
                            /_/g,
                            " "
                          )}
                        </strong>

                        <span>
                          {operation.rows_removed !== undefined
                            ? `${operation.rows_removed} rows removed`
                            : operation.columns_filled !== undefined
                              ? `${(operation.columns_filled as string[]).length} columns filled`
                              : operation.description !== undefined
                                ? String(operation.description)
                                : "Operation completed"}
                        </span>
                      </div>
                    )
                  )}

                  {cleaningPreview.cleaning_report.skipped_columns
                    .length > 0 && (
                    <p className="error-message">
                      Skipped columns:{" "}
                      {cleaningPreview.cleaning_report.skipped_columns.join(
                        ", "
                      )}
                    </p>
                  )}
                </div>

                <div className="dataset-card">
                  <h3>Cleaned Dataset Preview</h3>

                  <p className="preview-summary">
                    Showing{" "}
                    {cleaningPreview.preview.preview_rows} records
                    out of {cleaningPreview.preview.total_rows} rows.
                  </p>

                  <div className="table-wrapper">
                    <table>
                      <thead>
                        <tr>
                          {cleaningPreview.preview.columns.map(
                            (column) => (
                              <th key={column}>{column}</th>
                            )
                          )}
                        </tr>
                      </thead>

                      <tbody>
                        {cleaningPreview.preview.records.map(
                          (row, index) => (
                            <tr key={index}>
                              {cleaningPreview.preview.columns.map(
                                (column) => (
                                  <td key={column}>
                                    {row[column] === null ||
                                    row[column] === undefined
                                      ? "—"
                                      : String(row[column])}
                                  </td>
                                )
                              )}
                            </tr>
                          )
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="cleaning-save-actions">
                  <button
                    type="button"
                    className="primary-button"
                    onClick={handleSaveCleanedDataset}
                    disabled={savingCleanedDataset}
                  >
                    {savingCleanedDataset
                      ? "Saving..."
                      : "Save as New Dataset"}
                  </button>
                </div>
              </>
            )}
          </section>
        )}

        {/* ======================================
            PAGE 4: AI ANALYTICS ASSISTANT
        ====================================== */}

        {activePage === "assistant" && (
          <Chatbot datasets={datasets} />
        )}
      </main>
    </div>
  );
}

export default App;

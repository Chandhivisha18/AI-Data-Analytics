
import React, { useEffect, useRef, useState } from "react";
import {
  sendChatMessage,
  type Dataset,
  type ChatResponse,
} from "../services/api";

interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  result?: ChatResponse;
}

interface ChatbotProps {
  datasets: Dataset[];
}

declare global {
  interface Window {
    metabaseConfig?: {
      theme: {
        preset: string;
      };
      isGuest: boolean;
      instanceUrl: string;
    };
  }
}

let metabaseScriptPromise: Promise<void> | null = null;

function loadMetabaseScript(instanceUrl: string): Promise<void> {
  if (customElements.get("metabase-question")) {
    return Promise.resolve();
  }

  if (metabaseScriptPromise) {
    return metabaseScriptPromise;
  }

  metabaseScriptPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");

    script.src = `${instanceUrl}/app/embed.js`;
    script.async = true;

    script.onload = async () => {
      try {
        await customElements.whenDefined("metabase-question");
        resolve();
      } catch {
        metabaseScriptPromise = null;
        reject(
          new Error(
            "Metabase visualization component was not registered."
          )
        );
      }
    };

    script.onerror = () => {
      metabaseScriptPromise = null;
      reject(
        new Error("Unable to load the Metabase embedding script.")
      );
    };

    document.head.appendChild(script);
  });

  return metabaseScriptPromise;
}

interface MetabaseVisualizationProps {
  token: string;
  metabaseUrl: string;
  displayType: string;
}

function MetabaseVisualization({
  token,
  metabaseUrl,
  displayType,
}: MetabaseVisualizationProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let cancelled = false;

    async function renderVisualization() {
      setLoading(true);
      setError("");

      try {
        window.metabaseConfig = {
          theme: {
            preset: "light",
          },
          isGuest: true,
          instanceUrl: metabaseUrl,
        };

        await loadMetabaseScript(metabaseUrl);

        if (cancelled || !containerRef.current) {
          return;
        }

        const element = document.createElement("metabase-question");

        element.setAttribute("token", token);
        element.setAttribute("with-title", "true");
        element.setAttribute("with-downloads", "true");

        containerRef.current.replaceChildren(element);

        setLoading(false);
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to display the Metabase visualization."
          );

          setLoading(false);
        }
      }
    }

    renderVisualization();

    return () => {
      cancelled = true;
      containerRef.current?.replaceChildren();
    };
  }, [token, metabaseUrl, refreshKey]);

  return (
    <div className="chat-metabase-visualization">
      <div className="chat-visualization-toolbar">
        <div className="chat-visualization-heading">
          <h4>Data Visualization</h4>
          <span>{displayType.toUpperCase()}</span>
        </div>

        <button
          type="button"
          className="chat-chart-refresh-button"
          onClick={() => setRefreshKey((previous) => previous + 1)}
          disabled={loading}
          title="Refresh this visualization only"
        >
          <span
            className={loading ? "refresh-icon spinning" : "refresh-icon"}
          >
            ↻
          </span>
          Refresh
        </button>
      </div>

      {loading && (
        <p className="metabase-loading-message">
          Loading Metabase visualization...
        </p>
      )}

      {error && <div className="error-message">{error}</div>}

      <div
        ref={containerRef}
        className="metabase-chart-container"
      />
    </div>
  );
}

// A single numeric result is a KPI, not a chart or table.
function isScalarResult(result: ChatResponse): boolean {
  if (
    result.rows.length !== 1 ||
    result.columns.length !== 1
  ) {
    return false;
  }

  const value = result.rows[0]?.[result.columns[0]];

  return (
    typeof value === "number" &&
    Number.isFinite(value)
  );
}

function formatScalarValue(value: unknown): string {
  if (typeof value === "number") {
    return new Intl.NumberFormat(undefined, {
      maximumFractionDigits: 4,
    }).format(value);
  }

  return String(value ?? "—");
}

function Chatbot({ datasets }: ChatbotProps) {
  const [selectedDataset, setSelectedDataset] = useState<number | "">("");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSendMessage(event: React.FormEvent) {
    event.preventDefault();

    if (!selectedDataset) {
      setError("Please select a dataset first.");
      return;
    }

    if (!question.trim()) {
      setError("Please enter a question.");
      return;
    }

    const userQuestion = question.trim();

    const userMessage: ChatMessage = {
      id: Date.now(),
      role: "user",
      content: userQuestion,
    };

    setMessages((previous) => [...previous, userMessage]);
    setQuestion("");
    setLoading(true);
    setError("");

    try {
      const result = await sendChatMessage({
        dataset_id: Number(selectedDataset),
        message: userQuestion,
      });

      const assistantMessage: ChatMessage = {
        id: Date.now() + 1,
        role: "assistant",
        content: result.response,
        result,
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to process your question."
      );
    } finally {
      setLoading(false);
    }
  }

  function handleClearChat() {
    setMessages([]);
    setError("");
  }

  return (
    <section className="content-section chatbot-section">
      <div className="section-heading">
        <div>
          <h2>AI Data Analytics Assistant</h2>
          <p>
            Ask questions about your dataset using natural language.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={handleClearChat}
          disabled={messages.length === 0 || loading}
        >
          Clear Chat
        </button>
      </div>

      <div className="dataset-card chatbot-card">
        <div className="chat-dataset-selector">
          <label htmlFor="chat-dataset">Select Dataset</label>

          <select
            id="chat-dataset"
            value={selectedDataset}
            onChange={(event) => {
              setSelectedDataset(
                event.target.value
                  ? Number(event.target.value)
                  : ""
              );

              setMessages([]);
              setError("");
            }}
            disabled={loading}
          >
            <option value="">Choose a dataset</option>

            {datasets.map((dataset) => (
              <option key={dataset.id} value={dataset.id}>
                {dataset.dataset_name} (ID: {dataset.id})
              </option>
            ))}
          </select>
        </div>

        <div className="chat-messages">
          {messages.length === 0 ? (
            <div className="chat-empty-state">
              <div className="chat-empty-icon">✦</div>

              <h3>Ask your data anything</h3>

              <p>
                Select a dataset and ask a question.
                The AI will analyze your data and return insights.
              </p>

              <div className="chat-examples">
                <span>Example questions</span>

                <button
                  type="button"
                  onClick={() =>
                    setQuestion("Show me the first 10 records")
                  }
                  disabled={!selectedDataset || loading}
                >
                  Show me the first 10 records
                </button>

                <button
                  type="button"
                  onClick={() =>
                    setQuestion("What is the total quantity?")
                  }
                  disabled={!selectedDataset || loading}
                >
                  What is the total quantity?
                </button>

                <button
                  type="button"
                  onClick={() =>
                    setQuestion("Compare total quantity by product")
                  }
                  disabled={!selectedDataset || loading}
                >
                  Compare total quantity by product
                </button>
              </div>
            </div>
          ) : (
            messages.map((message) => {
              const result = message.result;
              const scalar = result ? isScalarResult(result) : false;

              const chartTypes = ["bar", "line", "pie", "area"];

              const shouldShowChart =
                !!result?.visualization &&
                !scalar &&
                chartTypes.includes(result.visualization.type);

              return (
                <div
                  key={message.id}
                  className={`chat-message ${message.role}`}
                >
                  <div className="chat-message-label">
                    {message.role === "user"
                      ? "You"
                      : "AI Assistant"}
                  </div>

                  <div className="chat-message-content">
                    {message.content}
                  </div>

                  {result && (
                    <div className="chat-result">
                      <div className="chat-result-header">
                        <h4>Query Results</h4>
                        <span>{result.row_count} row(s)</span>
                      </div>

                      {scalar && (
                        <div className="chat-scalar-card">
                          <span>{result.columns[0]}</span>
                          <strong>
                            {formatScalarValue(
                              result.rows[0][result.columns[0]]
                            )}
                          </strong>
                        </div>
                      )}

                      {!scalar &&
                        result.columns.length > 0 &&
                        !shouldShowChart && (
                          <div className="table-wrapper chat-result-table">
                            <table>
                              <thead>
                                <tr>
                                  {result.columns.map((column) => (
                                    <th key={column}>{column}</th>
                                  ))}
                                </tr>
                              </thead>

                              <tbody>
                                {result.rows.map((row, index) => (
                                  <tr key={index}>
                                    {result.columns.map((column) => (
                                      <td key={column}>
                                        {row[column] === null ||
                                        row[column] === undefined
                                          ? "—"
                                          : typeof row[column] === "object"
                                            ? JSON.stringify(row[column])
                                            : String(row[column])}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}

                      {shouldShowChart && result.visualization && (
                        <div className="chat-visualization-section">
                          <MetabaseVisualization
                            token={result.visualization.token}
                            metabaseUrl={
                              result.visualization.metabase_url
                            }
                            displayType={result.visualization.type}
                          />
                        </div>
                      )}

                      {!scalar &&
                        result.visualization_error &&
                        !shouldShowChart && (
                          <div className="error-message">
                            Visualization could not be created:{" "}
                            {result.visualization_error}
                          </div>
                        )}

                      <div className="chat-model-info">
                        Model: {result.model}
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}

          {loading && (
            <div className="chat-loading">
              <span className="chat-loading-dot"></span>
              <span className="chat-loading-dot"></span>
              <span className="chat-loading-dot"></span>
              <span>Analyzing your dataset...</span>
            </div>
          )}
        </div>

        {error && <div className="error-message">{error}</div>}

        <form
          className="chat-input-area"
          onSubmit={handleSendMessage}
        >
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question about your dataset..."
            rows={2}
            disabled={!selectedDataset || loading}
            onKeyDown={(event) => {
              if (
                event.key === "Enter" &&
                !event.shiftKey
              ) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
          />

          <button
            type="submit"
            className="primary-button"
            disabled={
              !selectedDataset ||
              !question.trim() ||
              loading
            }
          >
            {loading ? "Analyzing..." : "Send"}
          </button>
        </form>

        <p className="chat-input-hint">
          Press Enter to send · Shift + Enter for a new line
        </p>
      </div>
    </section>
  );
}

export default Chatbot;

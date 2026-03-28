import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { apiClient } from "../services/api";
import { useWebSocket } from "../hooks/useWebSocket";
import { DocumentDetail, ProcessingEvent } from "../types";
import { AlertCircle, CheckCircle, Clock, Loader } from "lucide-react";

export const DetailPage: React.FC = () => {
  const { documentId } = useParams<{ documentId: string }>();
  const [documentDetail, setDocumentDetail] = useState<DocumentDetail | null>(
    null,
  );
  const [events, setEvents] = useState<ProcessingEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [editMode, setEditMode] = useState(false);
  const [editData, setEditData] = useState<Record<string, any> | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const { progress, isConnected } = useWebSocket(documentId || "");

  useEffect(() => {
    if (!documentId) return;

    const docId = parseInt(documentId);

    const loadData = async () => {
      try {
        const doc = await apiClient.getDocument(docId);
        setDocumentDetail(doc);
        setEditData(doc.reviewed_data || doc.extracted_data || null);

        const eventsData = await apiClient.getDocumentEvents(docId);
        setEvents(eventsData.events);
      } catch (error) {
        setMessage("Failed to load document");
        console.error(error);
      } finally {
        setLoading(false);
      }
    };

    loadData();
    // Polling for updates
    const interval = setInterval(loadData, 2000);
    return () => clearInterval(interval);
  }, [documentId]);

  const handleSaveReview = async () => {
    if (!documentId || !editData) return;

    try {
      const updated = await apiClient.updateDocumentReview(
        parseInt(documentId),
        editData,
        true,
      );
      setDocumentDetail(updated);
      setEditMode(false);
      setMessage("Document finalized successfully");
    } catch (error) {
      setMessage("Failed to save review");
      console.error(error);
    }
  };

  const handleExport = async (format: "json" | "csv") => {
    if (!documentId) return;

    try {
      const blob = await apiClient.exportDocument(parseInt(documentId), format);
      const url = window.URL.createObjectURL(blob);
      const anchor = window.document.createElement("a");
      anchor.href = url;
      anchor.download = `document.${format}`;
      window.document.body.appendChild(anchor);
      anchor.click();
      window.URL.revokeObjectURL(url);
      window.document.body.removeChild(anchor);
    } catch (error) {
      setMessage("Failed to export");
      console.error(error);
    }
  };

  const handleRetry = async () => {
    if (!documentId) return;

    try {
      await apiClient.retryDocument(parseInt(documentId));
      setMessage("Document queued for retry");
    } catch (error) {
      setMessage("Failed to retry document");
      console.error(error);
    }
  };

  if (loading) {
    return (
      <div className="container">
        <div className="card p-8 text-center">
          <Loader className="animate-spin mx-auto h-8 w-8 text-blue-600 mb-4" />
          <p>Loading document...</p>
        </div>
      </div>
    );
  }

  if (!documentDetail) {
    return (
      <div className="container">
        <div className="card p-8 text-center text-red-600">
          <AlertCircle className="inline-block h-8 w-8 mb-2" />
          <p>Document not found</p>
        </div>
      </div>
    );
  }

  const doc = documentDetail;

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle className="text-green-600" />;
      case "processing":
        return <Loader className="animate-spin text-blue-600" />;
      case "failed":
        return <AlertCircle className="text-red-600" />;
      case "queued":
        return <Clock className="text-gray-600" />;
      default:
        return null;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "completed":
        return "badge-success";
      case "processing":
        return "badge-processing";
      case "failed":
        return "badge-failed";
      case "queued":
        return "badge-queued";
      default:
        return "badge";
    }
  };

  return (
    <div className="container">
      {message && (
        <div
          className={`mb-4 p-4 rounded-lg ${message.includes("fail") ? "bg-red-100 text-red-800" : "bg-green-100 text-green-800"}`}
        >
          {message}
        </div>
      )}

      <div className="grid grid-cols-3 gap-6">
        {/* Main content */}
        <div className="col-span-2">
          {/* Document Header */}
          <div className="card p-6 mb-6">
            <div className="flex items-start justify-between">
              <div>
                <h1 className="text-3xl font-bold">
                  {documentDetail.original_filename}
                </h1>
                <p className="text-gray-600 mt-2">
                  Job ID: {documentDetail.job_id}
                </p>
              </div>
              <div className="flex items-center gap-2">
                {getStatusIcon(documentDetail.status)}
                <span
                  className={`badge ${getStatusColor(documentDetail.status)}`}
                >
                  {documentDetail.status.toUpperCase()}
                </span>
              </div>
            </div>

            {/* Progress Bar */}
            {doc.status !== "completed" && doc.status !== "failed" && (
              <div className="mt-6">
                <div className="flex justify-between mb-2">
                  <span className="text-sm font-medium">Progress</span>
                  <span className="text-sm">
                    {Math.round(documentDetail.progress)}%
                  </span>
                </div>
                <div className="progress-bar">
                  <div
                    className="progress-fill"
                    style={{ width: `${doc.progress}%` }}
                  ></div>
                </div>
              </div>
            )}
          </div>

          {/* Metadata */}
          <div className="card p-6 mb-6">
            <h2 className="text-xl font-semibold mb-4">Document Metadata</h2>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <p className="text-gray-600">File Type</p>
                <p className="font-medium">{doc.file_type}</p>
              </div>
              <div>
                <p className="text-gray-600">File Size</p>
                <p className="font-medium">
                  {(doc.file_size / 1024).toFixed(2)} KB
                </p>
              </div>
              <div>
                <p className="text-gray-600">Uploaded</p>
                <p className="font-medium">
                  {new Date(doc.created_at).toLocaleString()}
                </p>
              </div>
              <div>
                <p className="text-gray-600">Updated</p>
                <p className="font-medium">
                  {new Date(doc.updated_at).toLocaleString()}
                </p>
              </div>
            </div>
          </div>

          {/* Extracted Data */}
          {doc.extracted_data && (
            <div className="card p-6 mb-6">
              <h2 className="text-xl font-semibold mb-4">Extracted Data</h2>
              <div className="grid grid-cols-1 gap-4 text-sm">
                <div>
                  <p className="text-gray-600">Title</p>
                  <p className="font-medium">
                    {doc.extracted_data.title || "N/A"}
                  </p>
                </div>
                <div>
                  <p className="text-gray-600">Summary</p>
                  <p className="font-medium text-gray-800 break-words line-clamp-3">
                    {doc.extracted_data.summary || "N/A"}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <p className="text-gray-600 w-full">Keywords</p>
                  {Array.isArray(doc.extracted_data.keywords) &&
                  doc.extracted_data.keywords.length > 0 ? (
                    doc.extracted_data.keywords.map((keyword: string) => (
                      <span
                        key={keyword}
                        className="bg-blue-100 text-blue-800 px-2 py-1 rounded text-xs"
                      >
                        {keyword}
                      </span>
                    ))
                  ) : (
                    <span className="text-gray-500">No keywords available</span>
                  )}
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-gray-600">Word Count</p>
                    <p className="font-medium">
                      {doc.extracted_data.word_count ?? "N/A"}
                    </p>
                  </div>
                  <div>
                    <p className="text-gray-600">Page Count</p>
                    <p className="font-medium">
                      {doc.extracted_data.page_count !== undefined &&
                      doc.extracted_data.page_count !== null
                        ? `${doc.extracted_data.page_count} page${doc.extracted_data.page_count !== 1 ? "s" : ""}`
                        : "N/A"}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Edit Section */}
          {doc.status === "completed" && !doc.finalized && (
            <div className="card p-6 mb-6">
              <h2 className="text-xl font-semibold mb-4">Review & Edit</h2>
              {!editMode ? (
                <button
                  onClick={() => setEditMode(true)}
                  className="button-primary"
                >
                  Edit Results
                </button>
              ) : (
                <div>
                  <textarea
                    value={JSON.stringify(editData, null, 2)}
                    onChange={(e) => {
                      try {
                        setEditData(JSON.parse(e.target.value));
                      } catch {}
                    }}
                    className="input w-full h-48 font-mono text-sm"
                  />
                  <div className="flex gap-2 mt-4">
                    <button
                      onClick={handleSaveReview}
                      className="button-success"
                    >
                      Save & Finalize
                    </button>
                    <button
                      onClick={() => setEditMode(false)}
                      className="button-secondary"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Actions */}
          <div className="card p-6">
            <h2 className="text-xl font-semibold mb-4">Actions</h2>
            <div className="flex flex-wrap gap-2">
              {doc.status === "completed" && (
                <>
                  <button
                    onClick={() => handleExport("json")}
                    className="button-primary button-small"
                  >
                    Export JSON
                  </button>
                  <button
                    onClick={() => handleExport("csv")}
                    className="button-primary button-small"
                  >
                    Export CSV
                  </button>
                </>
              )}
              {doc.status === "failed" && doc.retry_count < 3 && (
                <button
                  onClick={handleRetry}
                  className="button-success button-small"
                >
                  Retry Processing
                </button>
              )}
              {doc.status === "failed" && doc.error_message && (
                <div className="w-full bg-red-100 p-3 rounded text-red-800 text-sm">
                  <strong>Error:</strong> {doc.error_message}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Sidebar - Events */}
        <div className="card p-6 h-fit">
          <h2 className="text-xl font-semibold mb-4">Processing Events</h2>
          <div className="space-y-3 max-h-96 overflow-y-auto text-sm">
            {events.length === 0 ? (
              <p className="text-gray-500">No events yet</p>
            ) : (
              events.map((event) => (
                <div
                  key={event.id}
                  className="border-l-4 border-blue-500 pl-3 py-2"
                >
                  <p className="font-medium">{event.event_type}</p>
                  <p className="text-gray-600 text-xs">{event.stage}</p>
                  <p className="text-gray-500 text-xs">
                    {new Date(event.timestamp).toLocaleTimeString()}
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default DetailPage;

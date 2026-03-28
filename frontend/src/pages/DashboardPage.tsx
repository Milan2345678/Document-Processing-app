import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiClient } from "../services/api";
import { Document, Statistics } from "../types";
import {
  CheckCircle,
  Loader,
  AlertCircle,
  Eye,
  Download,
  RotateCcw,
} from "lucide-react";

export const DashboardPage: React.FC = () => {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [statistics, setStatistics] = useState<Statistics | null>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState("desc");

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 3000); // Refresh every 3 seconds
    return () => clearInterval(interval);
  }, [filter, searchQuery, sortBy, sortOrder]);

  const loadData = async () => {
    try {
      setLoading(true);
      const [docsResponse, statsResponse] = await Promise.all([
        apiClient.listDocuments(
          filter || undefined,
          searchQuery || undefined,
          sortBy,
          sortOrder,
        ),
        apiClient.getStatistics(),
      ]);

      setDocuments(docsResponse.documents);
      setStatistics(statsResponse);
    } catch (error) {
      console.error("Failed to load data:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleRetry = async (documentId: number, e: React.MouseEvent) => {
    e.preventDefault();
    try {
      await apiClient.retryDocument(documentId);
      await loadData();
    } catch (error) {
      console.error("Failed to retry:", error);
    }
  };

  const handleExport = async (
    documentId: number,
    format: "json" | "csv",
    e: React.MouseEvent,
  ) => {
    e.preventDefault();
    try {
      const blob = await apiClient.exportDocument(documentId, format);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `document.${format}`;
      document.body.appendChild(link);
      link.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(link);
    } catch (error) {
      console.error("Export failed:", error);
    }
  };

  const getStatusBadge = (status: string) => {
    const baseClass = "badge";
    switch (status) {
      case "completed":
        return `${baseClass} badge-success`;
      case "processing":
        return `${baseClass} badge-processing`;
      case "failed":
        return `${baseClass} badge-failed`;
      case "queued":
        return `${baseClass} badge-queued`;
      default:
        return baseClass;
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle className="w-4 h-4 text-green-600" />;
      case "processing":
        return <Loader className="w-4 h-4 text-blue-600 animate-spin" />;
      case "failed":
        return <AlertCircle className="w-4 h-4 text-red-600" />;
      default:
        return null;
    }
  };

  return (
    <div className="container">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <h1 className="text-3xl font-bold">Document Dashboard</h1>
        <Link to="/upload" className="button-primary">
          Upload Documents
        </Link>
      </div>

      {/* Statistics */}
      {statistics && (
        <div className="grid grid-cols-5 gap-4 mb-8">
          <StatCard label="Total" value={statistics.total} color="blue" />
          <StatCard label="Queued" value={statistics.queued} color="gray" />
          <StatCard
            label="Processing"
            value={statistics.processing}
            color="yellow"
          />
          <StatCard
            label="Completed"
            value={statistics.completed}
            color="green"
          />
          <StatCard label="Failed" value={statistics.failed} color="red" />
        </div>
      )}

      {/* Filters */}
      <div className="card p-6 mb-6">
        <div className="grid grid-cols-4 gap-4">
          <input
            type="text"
            placeholder="Search by filename..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="input"
          />
          <select
            value={filter || ""}
            onChange={(e) => setFilter(e.target.value || null)}
            className="input"
          >
            <option value="">All Status</option>
            <option value="queued">Queued</option>
            <option value="processing">Processing</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="input"
          >
            <option value="created_at">Date Created</option>
            <option value="updated_at">Date Updated</option>
            <option value="file_size">File Size</option>
          </select>
          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value)}
            className="input"
          >
            <option value="desc">Descending</option>
            <option value="asc">Ascending</option>
          </select>
        </div>
      </div>

      {/* Documents Table */}
      <div className="card overflow-hidden">
        {loading && !documents.length ? (
          <div className="p-8 text-center">
            <Loader className="animate-spin mx-auto h-8 w-8 text-blue-600 mb-4" />
            <p>Loading documents...</p>
          </div>
        ) : documents.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            <p>
              No documents found.{" "}
              <Link to="/upload" className="text-blue-600 hover:underline">
                Upload one
              </Link>
              .
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="px-6 py-3 text-left text-sm font-semibold">
                    Filename
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-semibold">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-semibold">
                    Progress
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-semibold">
                    Type
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-semibold">
                    Created
                  </th>
                  <th className="px-6 py-3 text-left text-sm font-semibold">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4">
                      <Link
                        to={`/documents/${doc.id}`}
                        className="text-blue-600 hover:underline font-medium"
                      >
                        {doc.original_filename}
                      </Link>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-2">
                        {getStatusIcon(doc.status)}
                        <span className={getStatusBadge(doc.status)}>
                          {doc.status.charAt(0).toUpperCase() +
                            doc.status.slice(1)}
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <div className="w-32">
                        <div className="progress-bar">
                          <div
                            className="progress-fill"
                            style={{ width: `${doc.progress}%` }}
                          ></div>
                        </div>
                        <p className="text-xs text-gray-600 mt-1">
                          {Math.round(doc.progress)}%
                        </p>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-sm">{doc.file_type}</td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-2">
                        <Link
                          to={`/documents/${doc.id}`}
                          className="text-gray-600 hover:text-blue-600"
                          title="View details"
                        >
                          <Eye className="w-4 h-4" />
                        </Link>
                        {doc.status === "completed" && (
                          <button
                            onClick={(e) => handleExport(doc.id, "json", e)}
                            className="text-gray-600 hover:text-green-600"
                            title="Export as JSON"
                          >
                            <Download className="w-4 h-4" />
                          </button>
                        )}
                        {doc.status === "failed" && (
                          <button
                            onClick={(e) => handleRetry(doc.id, e)}
                            className="text-gray-600 hover:text-orange-600"
                            title="Retry processing"
                          >
                            <RotateCcw className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

interface StatCardProps {
  label: string;
  value: number;
  color: string;
}

const StatCard: React.FC<StatCardProps> = ({ label, value, color }) => {
  const colorMap: Record<string, string> = {
    blue: "bg-blue-50 border-blue-200",
    gray: "bg-gray-50 border-gray-200",
    yellow: "bg-yellow-50 border-yellow-200",
    green: "bg-green-50 border-green-200",
    red: "bg-red-50 border-red-200",
  };

  return (
    <div className={`card p-6 border-l-4 border-opacity-50 ${colorMap[color]}`}>
      <p className="text-gray-600 text-sm">{label}</p>
      <p className="text-3xl font-bold">{value}</p>
    </div>
  );
};

export default DashboardPage;

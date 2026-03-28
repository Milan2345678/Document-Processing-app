import React from "react";
import { Upload } from "lucide-react";
import { apiClient } from "../services/api";
import { useDocumentStore } from "../store/documentStore";

export const UploadPage: React.FC = () => {
  const [isDragging, setIsDragging] = React.useState(false);
  const [files, setFiles] = React.useState<File[]>([]);
  const [uploading, setUploading] = React.useState(false);
  const [message, setMessage] = React.useState<{
    type: string;
    text: string;
  } | null>(null);
  const fileInputRef = React.useRef<HTMLInputElement>(null);
  const addDocument = useDocumentStore((state) => state.addDocument);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const droppedFiles = Array.from(e.dataTransfer.files);
    setFiles((prev) => [...prev, ...droppedFiles]);
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const selectedFiles = Array.from(e.target.files);
      setFiles((prev) => [...prev, ...selectedFiles]);
    }
  };

  const removeFile = (index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (files.length === 0) {
      setMessage({ type: "error", text: "Please select files to upload" });
      return;
    }

    setUploading(true);
    setMessage(null);

    try {
      const response = await apiClient.uploadDocuments(files);

      if (response.successful > 0) {
        setMessage({
          type: "success",
          text: `Successfully uploaded ${response.successful} file(s)`,
        });
        response.uploaded.forEach(
          (doc: {
            id: number;
            job_id: string;
            original_filename: string;
            created_at: string;
          }) => {
            addDocument({
              id: doc.id,
              job_id: doc.job_id,
              original_filename: doc.original_filename,
              status: "queued",
              progress: 0,
              file_type: "",
              file_size: 0,
              created_at: doc.created_at,
              updated_at: doc.created_at,
              finalized: false,
            });
          },
        );
        setFiles([]);
      }

      if (response.errors.length > 0) {
        const errorText = response.errors
          .map((e) => `${e.file}: ${e.error}`)
          .join(", ");
        setMessage({ type: "error", text: `Upload errors: ${errorText}` });
      }
    } catch (error) {
      setMessage({ type: "error", text: "Failed to upload files" });
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="container">
      <div className="card p-8">
        <h1 className="text-3xl font-bold mb-8">Upload Documents</h1>

        {message && (
          <div
            className={`mb-6 p-4 rounded-lg ${
              message.type === "success"
                ? "bg-green-100 text-green-800"
                : "bg-red-100 text-red-800"
            }`}
          >
            {message.text}
          </div>
        )}

        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
            isDragging
              ? "border-blue-500 bg-blue-50"
              : "border-gray-300 hover:border-gray-400"
          }`}
          onClick={() => fileInputRef.current?.click()}
        >
          <Upload className="mx-auto h-12 w-12 text-gray-400 mb-4" />
          <p className="text-lg font-medium mb-2">Drag and drop files here</p>
          <p className="text-gray-600 text-sm">or click to select files</p>
          <p className="text-gray-500 text-xs mt-2">
            Supported: PDF, TXT, DOCX, DOC, XLSX, XLS (Max 50MB)
          </p>

          <input
            ref={fileInputRef}
            type="file"
            multiple
            onChange={handleFileSelect}
            className="hidden"
            accept=".pdf,.txt,.docx,.doc,.xlsx,.xls"
          />
        </div>

        {files.length > 0 && (
          <div className="mt-8">
            <h2 className="text-xl font-semibold mb-4">
              Selected Files ({files.length})
            </h2>
            <div className="space-y-2 mb-6">
              {files.map((file, index) => (
                <div
                  key={`${file.name}-${index}`}
                  className="flex items-center justify-between bg-gray-100 p-3 rounded"
                >
                  <div>
                    <p className="font-medium">{file.name}</p>
                    <p className="text-sm text-gray-600">
                      {(file.size / 1024).toFixed(2)} KB
                    </p>
                  </div>
                  <button
                    onClick={() => removeFile(index)}
                    className="text-red-600 hover:text-red-800 font-medium"
                  >
                    Remove
                  </button>
                </div>
              ))}
            </div>

            <button
              onClick={handleUpload}
              disabled={uploading}
              className="button-primary w-full"
            >
              {uploading ? "Uploading..." : `Upload ${files.length} File(s)`}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default UploadPage;

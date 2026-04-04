import axios, { AxiosInstance } from "axios";
import {
  Document,
  ListResponse,
  UploadResponse,
  DocumentDetail,
  ProcessingEvent,
  Statistics,
} from "../types";

const API_URL = import.meta.env.VITE_API_URL || "";

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_URL,
      headers: {
        "Content-Type": "application/json",
      },
    });

    // Add response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        console.error("API Error:", error);
        return Promise.reject(error);
      },
    );
  }

  // Health check
  async healthCheck(): Promise<boolean> {
    try {
      const response = await this.client.get("/health");
      return response.data.status === "healthy";
    } catch {
      return false;
    }
  }

  // Statistics
  async getStatistics(): Promise<Statistics> {
    const response = await this.client.get("/statistics");
    return response.data;
  }

  // Upload documents
  async uploadDocuments(files: File[]): Promise<UploadResponse> {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append("files", file);
    });

    const response = await this.client.post("/documents/upload", formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });
    return response.data;
  }

  // List documents
  async listDocuments(
    status?: string,
    search?: string,
    sortBy?: string,
    sortOrder?: string,
    skip?: number,
    limit?: number,
  ): Promise<ListResponse> {
    const response = await this.client.get("/documents", {
      params: {
        status,
        search,
        sort_by: sortBy,
        sort_order: sortOrder,
        skip: skip || 0,
        limit: limit || 50,
      },
    });
    return response.data;
  }

  // Get document details
  async getDocument(documentId: number): Promise<DocumentDetail> {
    const response = await this.client.get(`/documents/${documentId}`);
    return response.data;
  }

  // Update document review
  async updateDocumentReview(
    documentId: number,
    reviewedData: Record<string, any>,
    finalized: boolean,
  ): Promise<DocumentDetail> {
    const response = await this.client.post(`/documents/${documentId}/review`, {
      reviewed_data: reviewedData,
      finalized,
    });
    return response.data;
  }

  // Retry document
  async retryDocument(documentId: number): Promise<any> {
    const response = await this.client.post(`/documents/${documentId}/retry`);
    return response.data;
  }

  // Cancel document
  async cancelDocument(documentId: number): Promise<any> {
    const response = await this.client.post(`/documents/${documentId}/cancel`);
    return response.data;
  }

  // Get processing events
  async getDocumentEvents(
    documentId: number,
  ): Promise<{ job_id: string; events: ProcessingEvent[] }> {
    const response = await this.client.get(`/documents/${documentId}/events`);
    return response.data;
  }

  // Export document
  async exportDocument(
    documentId: number,
    format: "json" | "csv",
  ): Promise<Blob> {
    const response = await this.client.get(
      `/documents/${documentId}/export/${format}`,
      {
        responseType: "blob",
      },
    );
    return response.data;
  }

  // Batch export
  async batchExport(format: "json" | "csv", status?: string): Promise<Blob> {
    const response = await this.client.post(
      "/documents/batch-export",
      {},
      {
        params: { format, status },
        responseType: "blob",
      },
    );
    return response.data;
  }

  // WebSocket for progress
  connectProgress(
    jobId: string,
    onMessage: (data: any) => void,
    onError: (error: Event) => void,
  ): WebSocket {
    const wsUrl = API_URL
      ? `${API_URL.replace(/^http/, "ws")}/ws/progress/${jobId}`
      : `${window.location.protocol === "https:" ? "wss" : "ws"}://${window.location.host}/ws/progress/${jobId}`;
    const ws = new WebSocket(wsUrl);

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        onMessage(data);
      } catch (e) {
        console.error("Failed to parse WebSocket message:", e);
      }
    };

    ws.onerror = onError;

    return ws;
  }
}

export const apiClient = new ApiClient();

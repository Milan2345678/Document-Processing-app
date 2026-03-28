// API types and interfaces.

export interface Document {
  id: number;
  job_id: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  status: "queued" | "processing" | "completed" | "failed" | "cancelled";
  progress: number;
  current_stage?: string;
  error_message?: string;
  created_at: string;
  updated_at: string;
  finalized: boolean;
}

export interface DocumentDetail extends Document {
  parsed_content?: string;
  extracted_data?: Record<string, any>;
  reviewed_data?: Record<string, any>;
  retry_count: number;
  started_at?: string;
  completed_at?: string;
}

export interface UploadResponse {
  uploaded: Array<{
    id: number;
    job_id: string;
    original_filename: string;
    status: string;
    created_at: string;
  }>;
  errors: Array<{
    file: string;
    error: string;
  }>;
  total: number;
  successful: number;
}

export interface ListResponse {
  documents: Document[];
  total: number;
  skip: number;
  limit: number;
}

export interface ProgressEvent {
  job_id: string;
  event_type: string;
  stage?: string;
  progress: number;
  status: string;
  timestamp: string;
  details?: Record<string, any>;
}

export interface Statistics {
  total: number;
  queued: number;
  processing: number;
  completed: number;
  failed: number;
  finalized: number;
}

export interface ProcessingEvent {
  id: number;
  job_id: string;
  event_type: string;
  stage: string;
  status: string;
  details: Record<string, any>;
  timestamp: string;
}

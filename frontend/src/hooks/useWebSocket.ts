import { useState, useEffect, useRef } from "react";
import { ProgressEvent } from "../types";

export const useWebSocket = (jobId: string) => {
  const [progress, setProgress] = useState<ProgressEvent | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const wsUrl = `${import.meta.env.VITE_WS_URL || "ws://localhost:8000"}/ws/progress/${jobId}`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      console.log(`Connected to progress stream for job ${jobId}`);
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setProgress(data);
      } catch (e) {
        console.error("Failed to parse WebSocket message:", e);
      }
    };

    ws.onerror = (error) => {
      console.error("WebSocket error:", error);
      setIsConnected(false);
    };

    ws.onclose = () => {
      console.log("Disconnected from progress stream");
      setIsConnected(false);
    };

    wsRef.current = ws;

    return () => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.close();
      }
    };
  }, [jobId]);

  return { progress, isConnected };
};

export const useApi = () => {
  return {
    healthCheck: async () => {
      const response = await fetch("http://localhost:8000/health");
      return response.json();
    },
  };
};

import React, { useEffect, useState } from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Link,
  Navigate,
} from "react-router-dom";
import { apiClient } from "./services/api";
import UploadPage from "./pages/UploadPage";
import DashboardPage from "./pages/DashboardPage";
import DetailPage from "./pages/DetailPage";

const App: React.FC = () => {
  const [isHealthy, setIsHealthy] = useState(false);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const healthy = await apiClient.healthCheck();
        setIsHealthy(healthy);
      } catch (error) {
        console.error("Health check failed:", error);
        setIsHealthy(false);
      } finally {
        setChecking(false);
      }
    };

    checkHealth();
    const interval = setInterval(checkHealth, 10000); // Check every 10 seconds
    return () => clearInterval(interval);
  }, []);

  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        {/* Header */}
        <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
          <div className="container flex items-center justify-between h-16">
            <Link to="/" className="text-2xl font-bold text-blue-600">
              📄 Document Processor
            </Link>
            <nav className="flex items-center gap-6">
              <Link
                to="/"
                className="text-gray-700 hover:text-blue-600 font-medium"
              >
                Dashboard
              </Link>
              <Link
                to="/upload"
                className="text-gray-700 hover:text-blue-600 font-medium"
              >
                Upload
              </Link>
              <div className="text-sm">
                {checking ? (
                  <span className="text-gray-600">Checking...</span>
                ) : isHealthy ? (
                  <span className="text-green-600 flex items-center gap-1">
                    <span className="w-2 h-2 bg-green-600 rounded-full"></span>
                    API Connected
                  </span>
                ) : (
                  <span className="text-red-600 flex items-center gap-1">
                    <span className="w-2 h-2 bg-red-600 rounded-full"></span>
                    API Offline
                  </span>
                )}
              </div>
            </nav>
          </div>
        </header>

        {/* Alert for offline mode */}
        {!isHealthy && !checking && (
          <div className="bg-yellow-50 border-b border-yellow-200 p-4 text-center text-yellow-800">
            ⚠️ Backend API is not available. Make sure the server is running on
            http://localhost:8000
          </div>
        )}

        {/* Routes */}
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/documents/:documentId" element={<DetailPage />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>

        {/* Footer */}
        <footer className="bg-white border-t border-gray-200 mt-12">
          <div className="container py-6 text-center text-gray-600 text-sm">
            <p>
              Document Processing System • Built with React, FastAPI, PostgreSQL
              & Celery
            </p>
          </div>
        </footer>
      </div>
    </Router>
  );
};

export default App;

import { useEffect, useState } from "react";
import "./App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const WipeLogCard = ({ log }) => {
  const getStatusColor = (status) => {
    switch (status) {
      case 'Completed Successfully':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'Failed':
        return 'bg-red-100 text-red-800 border-red-200';
      case 'In Progress':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const formatDateTime = (isoString) => {
    if (!isoString) return 'N/A';
    try {
      return new Date(isoString).toLocaleString();
    } catch {
      return isoString;
    }
  };

  const formatDuration = (minutes) => {
    if (!minutes) return 'N/A';
    if (minutes < 60) {
      return `${Math.round(minutes)} min`;
    }
    const hours = Math.floor(minutes / 60);
    const remainingMinutes = Math.round(minutes % 60);
    return `${hours}h ${remainingMinutes}min`;
  };

  return (
    <div className="bg-white rounded-lg shadow-md border border-gray-200 p-6 mb-4">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">#{log.id}</h3>
          <p className="text-sm text-gray-600 font-mono">{log.device_path}</p>
        </div>
        <span className={`px-3 py-1 rounded-full text-sm font-medium border ${getStatusColor(log.status)}`}>
          {log.status}
        </span>
      </div>
      
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
        <div>
          <p className="text-xs text-gray-500 uppercase tracking-wide">Size</p>
          <p className="font-semibold">{log.device_size_gb} GB</p>
        </div>
        <div>
          <p className="text-xs text-gray-500 uppercase tracking-wide">Passes</p>
          <p className="font-semibold">{log.passes_completed}/3</p>
        </div>
        <div>
          <p className="text-xs text-gray-500 uppercase tracking-wide">Duration</p>
          <p className="font-semibold">{formatDuration(log.duration_minutes)}</p>
        </div>
        <div>
          <p className="text-xs text-gray-500 uppercase tracking-wide">Operator</p>
          <p className="font-semibold">{log.operator}</p>
        </div>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
        <div>
          <p className="text-gray-500">Started:</p>
          <p className="font-medium">{formatDateTime(log.start_time)}</p>
        </div>
        <div>
          <p className="text-gray-500">Ended:</p>
          <p className="font-medium">{formatDateTime(log.end_time)}</p>
        </div>
      </div>
      
      {log.error_message && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded">
          <p className="text-sm text-red-700">
            <span className="font-medium">Error:</span> {log.error_message}
          </p>
        </div>
      )}
    </div>
  );
};

const SummaryCard = ({ title, value, subtitle, bgColor = "bg-white" }) => (
  <div className={`${bgColor} rounded-lg shadow-md border border-gray-200 p-6`}>
    <h3 className="text-sm text-gray-500 uppercase tracking-wide">{title}</h3>
    <p className="text-3xl font-bold text-gray-900 mt-2">{value}</p>
    {subtitle && <p className="text-sm text-gray-600 mt-1">{subtitle}</p>}
  </div>
);

const Home = () => {
  const [wipeLogs, setWipeLogs] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState('all');

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Fetch summary
      const summaryResponse = await axios.get(`${API}/wipe-summary`);
      setSummary(summaryResponse.data);
      
      // Fetch logs with filter
      const logsParams = filter !== 'all' ? { status: filter } : {};
      const logsResponse = await axios.get(`${API}/wipe-logs`, { params: logsParams });
      setWipeLogs(logsResponse.data);
      
    } catch (e) {
      console.error('Error fetching data:', e);
      setError('Failed to load data. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [filter]);

  const refreshData = () => {
    fetchData();
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading wipe verification data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="text-red-600 text-xl mb-4">⚠️ Error</div>
          <p className="text-gray-600 mb-4">{error}</p>
          <button 
            onClick={refreshData}
            className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
          >
            Try Again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">🔥 Digital Shredder</h1>
              <p className="text-gray-600 mt-1">Wipe Verification Portal</p>
            </div>
            <button 
              onClick={refreshData}
              className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
            >
              🔄 Refresh
            </button>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Summary Cards */}
        {summary && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6 mb-8">
            <SummaryCard 
              title="Total Wipes" 
              value={summary.total_wipes}
              bgColor="bg-blue-50 border-blue-200"
            />
            <SummaryCard 
              title="Successful" 
              value={summary.successful_wipes}
              bgColor="bg-green-50 border-green-200"
            />
            <SummaryCard 
              title="Failed" 
              value={summary.failed_wipes}
              bgColor="bg-red-50 border-red-200"
            />
            <SummaryCard 
              title="In Progress" 
              value={summary.in_progress_wipes}
              bgColor="bg-yellow-50 border-yellow-200"
            />
            <SummaryCard 
              title="Data Wiped" 
              value={`${summary.total_data_wiped_gb}`}
              subtitle="GB"
              bgColor="bg-purple-50 border-purple-200"
            />
          </div>
        )}

        {/* Filter Controls */}
        <div className="bg-white rounded-lg shadow-md border border-gray-200 p-4 mb-6">
          <div className="flex items-center space-x-4">
            <span className="text-sm font-medium text-gray-700">Filter by status:</span>
            <div className="flex space-x-2">
              {['all', 'Completed Successfully', 'Failed', 'In Progress'].map((status) => (
                <button
                  key={status}
                  onClick={() => setFilter(status)}
                  className={`px-3 py-1 rounded-full text-sm font-medium border transition-colors ${
                    filter === status
                      ? 'bg-blue-100 text-blue-800 border-blue-200'
                      : 'bg-gray-100 text-gray-700 border-gray-200 hover:bg-gray-200'
                  }`}
                >
                  {status === 'all' ? 'All' : status}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Wipe Logs */}
        <div>
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Wipe Operations {filter !== 'all' && `(${filter})`}
          </h2>
          
          {wipeLogs.length === 0 ? (
            <div className="bg-white rounded-lg shadow-md border border-gray-200 p-8 text-center">
              <div className="text-gray-400 text-4xl mb-4">📋</div>
              <p className="text-gray-600">No wipe operations found.</p>
              <p className="text-sm text-gray-500 mt-2">
                Run the Digital Shredder tool to see logs here.
              </p>
            </div>
          ) : (
            <div>
              {wipeLogs.map((log) => (
                <WipeLogCard key={log.id} log={log} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />}>
            <Route index element={<Home />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;

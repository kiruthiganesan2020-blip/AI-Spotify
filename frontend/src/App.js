import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Login from './components/Login';
import Chat from './components/Chat';
import { AuthProvider, useAuth } from './contexts/AuthContext';

function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? children : <Navigate to="/login" />;
}

function AppShell() {
  return (
    <ProtectedRoute>
      <div className="flex">
        <Sidebar />
        <Chat />
      </div>
    </ProtectedRoute>
  );
}

function App() {
  return (
    <AuthProvider>
      <Router basename={process.env.PUBLIC_URL || '/'}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<AppShell />} />
          <Route path="/search" element={<AppShell />} />
          <Route path="/library" element={<AppShell />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;

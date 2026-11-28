// App.jsx
import React from 'react';
import { Routes, Route } from 'react-router-dom';
import NavBar from './components/NavBar';
import LivePage from './pages/LivePage';
import LabPage from './pages/LabPage';
import ControlPage from './pages/ControlPage';
import HistoryPage from './pages/HistoryPage';
import AboutPage from './pages/AboutPage';
import NotFoundPage from './pages/NotFoundPage';
import { ReplayProvider } from './context/ReplayContext';

export default function App() {
  return (
    <ReplayProvider>
      <div className="app-layout">
        <NavBar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<LivePage />} />
            <Route path="/lab" element={<LabPage />} />
            <Route path="/control" element={<ControlPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/history/:id" element={<HistoryPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </main>
        <footer className="app-footer">
          <p>All GPS positions, wireless cellular links, packet loss, and sensor data are simulated for research and demonstration.</p>
        </footer>
      </div>
    </ReplayProvider>
  );
}

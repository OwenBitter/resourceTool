import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import ResourceLayout from './layouts/ResourceLayout';
import Dashboard from './pages/Dashboard';
import BookList from './pages/Books/BookList';
import BookDetail from './pages/Books/BookDetail';
import BookImport from './pages/Books/BookImport';
import ImageGallery from './pages/Images/ImageGallery';
import ImagePreview from './pages/Images/ImagePreview';
import ImageImport from './pages/Images/ImageImport';
import MovieList from './pages/Movies/MovieList';
import MovieDetail from './pages/Movies/MovieDetail';
import TagManager from './pages/Tags/TagManager';
import BackupManager from './pages/Backups/BackupManager';

const App: React.FC = () => {
  return (
    <Routes>
      <Route element={<ResourceLayout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/books" element={<BookList />} />
        <Route path="/books/import" element={<BookImport />} />
        <Route path="/books/:id" element={<BookDetail />} />
        <Route path="/images" element={<ImageGallery />} />
        <Route path="/images/import" element={<ImageImport />} />
        <Route path="/images/:id" element={<ImagePreview />} />
        <Route path="/movies" element={<MovieList />} />
        <Route path="/movies/:id" element={<MovieDetail />} />
        <Route path="/tags" element={<TagManager />} />
        <Route path="/backups" element={<BackupManager />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
};

export default App;

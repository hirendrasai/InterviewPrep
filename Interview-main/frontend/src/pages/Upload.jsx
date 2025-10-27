import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { toast } from 'sonner';
import { Upload as UploadIcon, FileText, Trash2, LogOut, MessageSquare, Sparkles } from 'lucide-react';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Upload() {
  const navigate = useNavigate();
  const [documents, setDocuments] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadType, setUploadType] = useState(null);
  const [loading, setLoading] = useState(true);

  const token = localStorage.getItem('token');

  const fetchDocuments = async () => {
    try {
      const response = await axios.get(`${API}/documents/list`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setDocuments(response.data);
    } catch (error) {
      toast.error('Failed to fetch documents');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const onDrop = useCallback(async (acceptedFiles, type) => {
    const file = acceptedFiles[0];
    if (!file) return;

    if (!file.name.endsWith('.pdf')) {
      toast.error('Only PDF files are allowed');
      return;
    }

    if (file.size > 2 * 1024 * 1024) {
      toast.error('File size must be less than 2MB');
      return;
    }

    setUploading(true);
    setUploadType(type);
    setUploadProgress(0);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('type', type);

    // Simulate progress
    const progressInterval = setInterval(() => {
      setUploadProgress(prev => {
        if (prev >= 90) {
          clearInterval(progressInterval);
          return 90;
        }
        return prev + 10;
      });
    }, 200);

    try {
      await axios.post(`${API}/documents/upload`, formData, {
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'multipart/form-data'
        }
      });

      clearInterval(progressInterval);
      setUploadProgress(100);
      toast.success(`${type === 'resume' ? 'Resume' : 'Job Description'} uploaded successfully!`);
      await fetchDocuments();
    } catch (error) {
      clearInterval(progressInterval);
      toast.error(error.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
      setUploadType(null);
      setTimeout(() => setUploadProgress(0), 1000);
    }
  }, [token]);

  const resumeDropzone = useDropzone({
    onDrop: (files) => onDrop(files, 'resume'),
    accept: { 'application/pdf': ['.pdf'] },
    multiple: false,
    disabled: uploading
  });

  const jdDropzone = useDropzone({
    onDrop: (files) => onDrop(files, 'jd'),
    accept: { 'application/pdf': ['.pdf'] },
    multiple: false,
    disabled: uploading
  });

  const handleDelete = async (docId) => {
    try {
      await axios.delete(`${API}/documents/${docId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success('Document deleted successfully');
      await fetchDocuments();
    } catch (error) {
      toast.error('Failed to delete document');
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    navigate('/');
  };

  const hasResume = documents.some(doc => doc.type === 'resume');
  const hasJD = documents.some(doc => doc.type === 'jd');
  const canStartChat = hasResume && hasJD;

  return (
    <div className="min-h-screen" style={{ background: 'linear-gradient(135deg, #a8edea 0%, #fed6e3 100%)' }}>
      {/* Header */}
      <header className="p-6 flex justify-between items-center">
        <div className="flex items-center gap-2">
          <Sparkles className="w-8 h-8 text-purple-600" />
          <h1 className="text-2xl font-bold text-gray-800" data-testid="app-logo">InterviewAI</h1>
        </div>
        <Button
          variant="ghost"
          onClick={handleLogout}
          className="text-gray-700 hover:bg-white/50"
          data-testid="logout-btn"
        >
          <LogOut className="w-4 h-4 mr-2" /> Logout
        </Button>
      </header>

      <main className="max-w-5xl mx-auto px-6 pb-12">
        <div className="text-center mb-12">
          <h1 className="text-4xl sm:text-5xl font-bold text-gray-900 mb-4" data-testid="upload-heading">
            Upload Your Documents
          </h1>
          <p className="text-base sm:text-lg text-gray-700">Upload both your resume and job description to start practicing</p>
        </div>

        {/* Upload Areas */}
        <div className="grid md:grid-cols-2 gap-8 mb-12">
          {/* Resume Upload */}
          <div>
            <div
              {...resumeDropzone.getRootProps()}
              className={`border-3 border-dashed rounded-3xl p-8 text-center cursor-pointer transition-all ${
                resumeDropzone.isDragActive
                  ? 'border-purple-600 bg-purple-50'
                  : 'border-purple-300 bg-white/60 backdrop-blur-sm hover:bg-white/80'
              } ${uploading ? 'opacity-50 cursor-not-allowed' : ''}`}
              data-testid="resume-dropzone"
            >
              <input {...resumeDropzone.getInputProps()} />
              <UploadIcon className="w-16 h-16 mx-auto mb-4 text-purple-600" />
              <h3 className="text-xl font-semibold text-gray-800 mb-2">Resume</h3>
              <p className="text-gray-600 mb-2">
                {resumeDropzone.isDragActive
                  ? 'Drop your resume here'
                  : 'Drag & drop your resume or click to browse'}
              </p>
              <p className="text-sm text-gray-500">PDF only, max 2MB</p>
            </div>

            {uploadType === 'resume' && uploadProgress > 0 && (
              <div className="mt-4" data-testid="resume-progress">
                <Progress value={uploadProgress} className="h-2" />
                <p className="text-sm text-center mt-2 text-gray-700">{uploadProgress}%</p>
              </div>
            )}
          </div>

          {/* JD Upload */}
          <div>
            <div
              {...jdDropzone.getRootProps()}
              className={`border-3 border-dashed rounded-3xl p-8 text-center cursor-pointer transition-all ${
                jdDropzone.isDragActive
                  ? 'border-purple-600 bg-purple-50'
                  : 'border-purple-300 bg-white/60 backdrop-blur-sm hover:bg-white/80'
              } ${uploading ? 'opacity-50 cursor-not-allowed' : ''}`}
              data-testid="jd-dropzone"
            >
              <input {...jdDropzone.getInputProps()} />
              <FileText className="w-16 h-16 mx-auto mb-4 text-purple-600" />
              <h3 className="text-xl font-semibold text-gray-800 mb-2">Job Description</h3>
              <p className="text-gray-600 mb-2">
                {jdDropzone.isDragActive
                  ? 'Drop your JD here'
                  : 'Drag & drop job description or click to browse'}
              </p>
              <p className="text-sm text-gray-500">PDF only, max 2MB</p>
            </div>

            {uploadType === 'jd' && uploadProgress > 0 && (
              <div className="mt-4" data-testid="jd-progress">
                <Progress value={uploadProgress} className="h-2" />
                <p className="text-sm text-center mt-2 text-gray-700">{uploadProgress}%</p>
              </div>
            )}
          </div>
        </div>

        {/* Uploaded Documents */}
        {documents.length > 0 && (
          <div className="bg-white/80 backdrop-blur-sm rounded-3xl p-8 shadow-lg mb-8" data-testid="documents-list">
            <h2 className="text-2xl font-semibold text-gray-800 mb-6">Uploaded Documents</h2>
            <div className="space-y-4">
              {documents.map(doc => (
                <div
                  key={doc.id}
                  className="flex items-center justify-between p-4 bg-purple-50 rounded-2xl"
                  data-testid={`document-${doc.type}`}
                >
                  <div className="flex items-center gap-3">
                    <FileText className="w-6 h-6 text-purple-600" />
                    <div>
                      <p className="font-semibold text-gray-800">{doc.filename}</p>
                      <p className="text-sm text-gray-600 capitalize">{doc.type}</p>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(doc.id)}
                    className="text-red-600 hover:bg-red-50"
                    data-testid={`delete-${doc.type}-btn`}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Start Chat Button */}
        <div className="text-center">
          <Button
            size="lg"
            disabled={!canStartChat}
            onClick={() => navigate('/chat')}
            className="bg-purple-600 hover:bg-purple-700 text-white px-12 py-6 text-lg rounded-full shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
            data-testid="start-chat-btn"
          >
            <MessageSquare className="mr-2" />
            {canStartChat ? 'Start Interview Practice' : 'Upload both documents to continue'}
          </Button>
        </div>
      </main>
    </div>
  );
}

import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { ArrowRight, Sparkles, FileText, MessageSquare } from 'lucide-react';

export default function Landing() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex flex-col relative overflow-hidden" style={{ background: 'linear-gradient(135deg, #fce7f3 0%, #e6f7fb 100%)' }}>
      {/* Decorative animated blobs */}
      <div className="hero-blob blob-1" aria-hidden="true" />
      <div className="hero-blob blob-2" aria-hidden="true" />
      {/* Header */}
  <header className="p-6 flex justify-between items-center relative z-20 no-drag focus-ring" tabIndex={-1}>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-purple-600 to-cyan-400 flex items-center justify-center shadow-md">
            <Sparkles className="w-6 h-6 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-gray-900 logo-fancy" data-testid="app-logo">InterviewAI</h1>
        </div>
        <div className="flex gap-3">
          <Button
            variant="ghost"
            onClick={() => navigate('/login')}
            className="text-gray-700 hover:bg-white/50"
            data-testid="login-btn"
          >
            Login
          </Button>
          <Button
            onClick={() => navigate('/signup')}
            className="bg-purple-600 hover:bg-purple-700 text-white"
            data-testid="signup-btn"
          >
            Sign Up
          </Button>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1 flex items-center justify-center px-6">
        <div className="max-w-4xl text-center space-y-8 relative z-30">
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold text-gray-900 leading-tight" data-testid="hero-heading">
            Ace Your Next Interview with
            <span className="text-purple-600"> AI-Powered</span> Practice
          </h1>
          
          <p className="text-base sm:text-lg text-gray-700 max-w-2xl mx-auto" data-testid="hero-description">
            Upload your resume and job description. Get personalized interview questions
            and receive intelligent feedback powered by AI.
          </p>

          <Button
            size="lg"
            onClick={() => navigate('/signup')}
            className="cta-unique px-8 py-4 text-lg rounded-3xl shadow-xl transition-transform transform hover:-translate-y-0.5 focus-ring"
            data-testid="get-started-btn"
          >
            Get Started <ArrowRight className="ml-2" />
          </Button>

          {/* Features */}
          <div className="grid md:grid-cols-3 gap-6 mt-16 features-grid">
            <div className="hero-glass p-6 rounded-2xl shadow-lg feature-card no-drag" data-testid="feature-upload">
              <FileText className="w-12 h-12 text-purple-600 mx-auto mb-4" />
              <h3 className="text-xl font-semibold text-gray-800 mb-2">Upload Documents</h3>
              <p className="text-gray-600">Simply upload your resume and job description as PDFs</p>
            </div>

            <div className="hero-glass p-6 rounded-2xl shadow-lg feature-card no-drag" data-testid="feature-questions">
              <Sparkles className="w-12 h-12 text-purple-600 mx-auto mb-4" />
              <h3 className="text-xl font-semibold text-gray-800 mb-2">Smart Questions</h3>
              <p className="text-gray-600">Get AI-generated questions tailored to the job role</p>
            </div>

            <div className="hero-glass p-6 rounded-2xl shadow-lg feature-card no-drag" data-testid="feature-feedback">
              <MessageSquare className="w-12 h-12 text-purple-600 mx-auto mb-4" />
              <h3 className="text-xl font-semibold text-gray-800 mb-2">Real-time Feedback</h3>
              <p className="text-gray-600">Receive scores and constructive feedback instantly</p>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="p-6 text-center text-gray-700">
        <p>&copy; 2024 InterviewAI. Powered by AI.</p>
      </footer>
    </div>
  );
}

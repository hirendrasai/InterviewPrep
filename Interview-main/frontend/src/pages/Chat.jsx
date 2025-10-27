import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { toast } from 'sonner';
import { ArrowLeft, Send, Sparkles, Loader2 } from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Chat() {
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);
  const messagesEndRef = useRef(null);
  const token = localStorage.getItem('token');

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    initializeChat();
  }, []);

  const initializeChat = async () => {
    try {
      const aiKey = localStorage.getItem('ai_key');
      const headers = { Authorization: `Bearer ${token}` };
      if (aiKey) headers['x-google-api-key'] = aiKey;

      const response = await axios.post(
        `${API}/chat/start`,
        {},
        { headers }
      );

      const questions = response.data.questions;
      const initialMessages = questions.map((q, idx) => ({
        role: 'assistant',
        content: q,
        id: `q-${idx}`
      }));

      setMessages(initialMessages);
      toast.success('Interview questions ready!');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to start chat');
      navigate('/upload');
    } finally {
      setInitializing(false);
    }
  };

  const handleSetApiKey = () => {
    // Always use the default Google API key unless user overrides
  const defaultKey = 'AIzaSyD5bPkvTxAmos7GT1HudZiDqxHUnF_8HUo';
    const current = localStorage.getItem('ai_key') || defaultKey;
    const value = window.prompt('Enter your Google API key (stored locally for development):', current);
    if (value !== null) {
      if (value.trim() === '' || value.trim() === defaultKey) {
        localStorage.setItem('ai_key', defaultKey);
        toast('Default Google API key set', {icon: 'ℹ️'});
      } else {
        localStorage.setItem('ai_key', value.trim());
        toast.success('API key saved locally');
      }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = {
      role: 'user',
      content: input,
      id: `u-${Date.now()}`
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const aiKey = localStorage.getItem('ai_key');
      const headers = { Authorization: `Bearer ${token}` };
      if (aiKey) headers['x-google-api-key'] = aiKey;

      const response = await axios.post(
        `${API}/chat/query`,
        { message: input },
        { headers }
      );

      const assistantMessage = {
        role: 'assistant',
        content: response.data.response,
        score: response.data.score,
        citations: response.data.citations,
        id: `a-${Date.now()}`
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to get response');
    } finally {
      setLoading(false);
    }
  };

  if (initializing) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #a8edea 0%, #fed6e3 100%)' }}>
        <div className="text-center" data-testid="loading-state">
          <Loader2 className="w-12 h-12 animate-spin text-purple-600 mx-auto mb-4" />
          <p className="text-xl text-gray-700">Generating interview questions...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col" style={{ background: 'linear-gradient(135deg, #a8edea 0%, #fed6e3 100%)' }}>
      {/* Header */}
      <header className="p-6 flex items-center gap-4 border-b border-purple-200">
        <Button
          variant="ghost"
          onClick={() => navigate('/upload')}
          className="text-gray-700 hover:bg-white/50"
          data-testid="back-btn"
        >
          <ArrowLeft className="w-4 h-4 mr-2" /> Back
        </Button>
        <div className="flex items-center gap-2">
          <Sparkles className="w-8 h-8 text-purple-600" />
          <h1 className="text-2xl font-bold text-gray-800" data-testid="chat-heading">AI Interview Practice</h1>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Button variant="ghost" onClick={handleSetApiKey} className="text-gray-700">Set API Key</Button>
        </div>
      </header>

      {/* Messages */}
      <main className="flex-1 overflow-y-auto px-6 py-8">
        <div className="max-w-3xl mx-auto space-y-6" data-testid="messages-container">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
              data-testid={`message-${message.role}`}
            >
              <div
                className={`max-w-[80%] rounded-3xl p-5 shadow-lg ${
                  message.role === 'user'
                    ? 'bg-purple-600 text-white'
                    : 'bg-white/80 backdrop-blur-sm text-gray-800'
                }`}
              >
                <p className="whitespace-pre-wrap">{message.content}</p>
                {message.score && (
                  <div className="mt-3 pt-3 border-t border-purple-200" data-testid="message-score">
                    <p className="font-semibold text-purple-600">Score: {message.score}/10</p>
                  </div>
                )}
                {message.citations && message.citations.length > 0 && (
                  <div className="mt-2 text-sm opacity-75" data-testid="message-citations">
                    <p>References: {message.citations.join(', ')}</p>
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex justify-start" data-testid="loading-indicator">
              <div className="bg-white/80 backdrop-blur-sm rounded-3xl p-5 shadow-lg">
                <Loader2 className="w-6 h-6 animate-spin text-purple-600" />
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </main>

      {/* Input */}
      <footer className="p-6 border-t border-purple-200">
        <form onSubmit={handleSubmit} className="max-w-3xl mx-auto">
          <div className="flex gap-3" data-testid="chat-input-container">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type your answer..."
              disabled={loading}
              className="flex-1 rounded-full px-6 py-6 text-base bg-white/80 backdrop-blur-sm"
              data-testid="chat-input"
            />
            <Button
              type="submit"
              disabled={loading || !input.trim()}
              className="bg-purple-600 hover:bg-purple-700 text-white rounded-full px-8 py-6"
              data-testid="send-btn"
            >
              <Send className="w-5 h-5" />
            </Button>
          </div>
        </form>
      </footer>
    </div>
  );
}

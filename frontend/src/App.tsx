import { useState } from 'react';
import { Video, Mic, RefreshCw, Sparkles } from 'lucide-react';
import TextToVideo from './components/TextToVideo';
import AudioToVideo from './components/AudioToVideo';
import LipSync from './components/LipSync';
import './index.css';

type Tab = 'text-to-video' | 'audio-to-video' | 'lip-sync';

function App() {
  const [activeTab, setActiveTab] = useState<Tab>('text-to-video');

  const tabs = [
    { id: 'text-to-video' as Tab, label: 'Text to Video', icon: Sparkles },
    { id: 'audio-to-video' as Tab, label: 'Audio to Video', icon: Mic },
    { id: 'lip-sync' as Tab, label: 'Lip Sync', icon: RefreshCw },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-950 via-gray-900 to-gray-950">
      <header className="border-b border-gray-800 bg-gray-900/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-purple-500 to-pink-500 rounded-xl">
              <Video className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">AI Video Generator</h1>
              <p className="text-sm text-gray-400">Create lip-synced videos with AI</p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8">
        <div className="flex gap-2 mb-8 bg-gray-900/50 p-1 rounded-xl w-fit">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all ${
                activeTab === tab.id
                  ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-lg'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </div>

        <div className="bg-gray-900/50 rounded-2xl border border-gray-800 p-6">
          {activeTab === 'text-to-video' && <TextToVideo />}
          {activeTab === 'audio-to-video' && <AudioToVideo />}
          {activeTab === 'lip-sync' && <LipSync />}
        </div>
      </main>

      <footer className="border-t border-gray-800 mt-16 py-6 text-center text-gray-500 text-sm">
        Powered by EchoMimic V3 | LatentSync | Hallo3 | Chatterbox TTS
      </footer>
    </div>
  );
}

export default App;

import { useState, useRef, useEffect } from 'react';
import { Upload, Play, Loader2, Download, ImageIcon } from 'lucide-react';
import { generateTextToVideo, getJobStatus, JobStatus } from '../api';

export default function TextToVideo() {
  const [image, setImage] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [text, setText] = useState('');
  const [animator, setAnimator] = useState('auto');
  const [emotion, setEmotion] = useState(1.0);
  const [enhancePrompt, setEnhancePrompt] = useState(true);
  const [scenePrompt, setScenePrompt] = useState('');
  const [jobId, setJobId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<JobStatus | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (jobId && jobStatus?.status !== 'completed' && jobStatus?.status !== 'failed') {
      interval = setInterval(async () => {
        try {
          const status = await getJobStatus(jobId);
          setJobStatus(status);
          if (status.status === 'completed' || status.status === 'failed') {
            setIsLoading(false);
          }
        } catch (e) {
          console.error('Failed to get job status:', e);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [jobId, jobStatus?.status]);

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setImage(file);
      const reader = new FileReader();
      reader.onloadend = () => setImagePreview(reader.result as string);
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = async () => {
    if (!image || !text) {
      setError('Please provide an image and text');
      return;
    }

    setIsLoading(true);
    setError(null);
    setJobStatus(null);

    try {
      const result = await generateTextToVideo(
        image,
        text,
        animator,
        emotion,
        enhancePrompt,
        scenePrompt || undefined
      );
      setJobId(result.job_id);
      setJobStatus({
        job_id: result.job_id,
        status: 'pending',
        progress: 0,
        message: 'Starting...',
        created_at: new Date().toISOString()
      });
    } catch (e: any) {
      setError(e.message || 'Failed to start generation');
      setIsLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
      <div className="space-y-6">
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">Portrait Image</label>
          <div
            onClick={() => fileInputRef.current?.click()}
            className="border-2 border-dashed border-gray-700 rounded-xl p-8 text-center cursor-pointer hover:border-purple-500 transition-colors"
          >
            {imagePreview ? (
              <img src={imagePreview} alt="Preview" className="max-h-64 mx-auto rounded-lg" />
            ) : (
              <div className="text-gray-500">
                <ImageIcon className="w-12 h-12 mx-auto mb-3" />
                <p>Click to upload portrait image</p>
              </div>
            )}
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            onChange={handleImageChange}
            className="hidden"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">Text to Speak</label>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Enter the text you want the character to say..."
            rows={4}
            className="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Animation Engine</label>
            <select
              value={animator}
              onChange={(e) => setAnimator(e.target.value)}
              className="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
            >
              <option value="auto">Auto Select</option>
              <option value="latentsync">LatentSync (8GB)</option>
              <option value="echomimic_v3">EchoMimic V3 (12GB)</option>
              <option value="hallo3">Hallo3 (24GB)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Emotion: {emotion.toFixed(1)}</label>
            <input
              type="range"
              min="0"
              max="2"
              step="0.1"
              value={emotion}
              onChange={(e) => setEmotion(parseFloat(e.target.value))}
              className="w-full mt-3"
            />
          </div>
        </div>

        <div className="flex items-center gap-3">
          <input
            type="checkbox"
            id="enhance"
            checked={enhancePrompt}
            onChange={(e) => setEnhancePrompt(e.target.checked)}
            className="w-4 h-4 rounded bg-gray-800 border-gray-700 text-purple-500"
          />
          <label htmlFor="enhance" className="text-sm text-gray-300">Enhance prompt with AI</label>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">Scene Description (optional)</label>
          <input
            type="text"
            value={scenePrompt}
            onChange={(e) => setScenePrompt(e.target.value)}
            placeholder="Describe the scene..."
            className="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
        </div>

        {error && (
          <div className="bg-red-500/20 border border-red-500 text-red-400 px-4 py-3 rounded-xl">
            {error}
          </div>
        )}

        <button
          onClick={handleSubmit}
          disabled={isLoading || !image || !text}
          className="w-full bg-gradient-to-r from-purple-500 to-pink-500 text-white font-semibold py-3 px-6 rounded-xl hover:opacity-90 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {isLoading ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" />
              Generating...
            </>
          ) : (
            <>
              <Play className="w-5 h-5" />
              Generate Video
            </>
          )}
        </button>
      </div>

      <div className="space-y-6">
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">Generated Video</label>
          <div className="bg-gray-800 rounded-xl aspect-video flex items-center justify-center">
            {jobStatus?.video_url ? (
              <video
                src={jobStatus.video_url}
                controls
                className="w-full h-full rounded-xl"
              />
            ) : (
              <div className="text-gray-500 text-center">
                <Play className="w-12 h-12 mx-auto mb-2" />
                <p>Video will appear here</p>
              </div>
            )}
          </div>
        </div>

        {jobStatus && (
          <div className="bg-gray-800 rounded-xl p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm text-gray-400">Status</span>
              <span className={`text-sm font-medium ${
                jobStatus.status === 'completed' ? 'text-green-400' :
                jobStatus.status === 'failed' ? 'text-red-400' :
                'text-yellow-400'
              }`}>
                {jobStatus.status.charAt(0).toUpperCase() + jobStatus.status.slice(1)}
              </span>
            </div>
            <div className="w-full bg-gray-700 rounded-full h-2 mb-2">
              <div
                className="bg-gradient-to-r from-purple-500 to-pink-500 h-2 rounded-full transition-all"
                style={{ width: `${jobStatus.progress * 100}%` }}
              />
            </div>
            <p className="text-sm text-gray-400">{jobStatus.message}</p>
            {jobStatus.error && (
              <p className="text-sm text-red-400 mt-2">{jobStatus.error}</p>
            )}
          </div>
        )}

        {jobStatus?.video_url && (
          <a
            href={jobStatus.video_url}
            download
            className="w-full bg-gray-800 text-white font-semibold py-3 px-6 rounded-xl hover:bg-gray-700 flex items-center justify-center gap-2"
          >
            <Download className="w-5 h-5" />
            Download Video
          </a>
        )}
      </div>
    </div>
  );
}

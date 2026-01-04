import { useState } from 'react';
import { Loader2, Upload, Play, Download, Music } from 'lucide-react';
import axios from 'axios';

export default function AudioToVideo() {
  const [audio, setAudio] = useState<File | null>(null);
  const [audioName, setAudioName] = useState<string | null>(null);
  const [image, setImage] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [model, setModel] = useState('echomimic');
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setImage(file);
      setImagePreview(URL.createObjectURL(file));
    }
  };

  const handleAudioChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setAudio(file);
      setAudioName(file.name);
    }
  };

  const pollJobStatus = async (id: string) => {
    const interval = setInterval(async () => {
      try {
        const response = await axios.get(`/api/jobs/${id}`);
        const { status, progress: jobProgress, result, error: jobError } = response.data;

        setProgress(jobProgress || 0);

        if (status === 'completed' && result) {
          clearInterval(interval);
          setVideoUrl(result.video_url);
          setLoading(false);
        } else if (status === 'failed') {
          clearInterval(interval);
          setError(jobError || 'Generation failed');
          setLoading(false);
        }
      } catch {
        clearInterval(interval);
        setError('Failed to check job status');
        setLoading(false);
      }
    }, 2000);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!audio || !image) return;

    setLoading(true);
    setError(null);
    setVideoUrl(null);
    setProgress(0);

    const formData = new FormData();
    formData.append('audio', audio);
    formData.append('image', image);
    formData.append('model', model);

    try {
      const response = await axios.post('/api/generate/audio-to-video', formData);
      pollJobStatus(response.data.job_id);
    } catch (err: unknown) {
      const errorMessage = axios.isAxiosError(err)
        ? err.response?.data?.detail || 'Failed to start generation'
        : 'Failed to start generation';
      setError(errorMessage);
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <h2 className="text-2xl font-bold text-white">Audio to Video</h2>
        <p className="text-gray-400">Generate a lip-synced video from audio and an image</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="grid md:grid-cols-2 gap-6">
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Reference Image
              </label>
              <div
                className="border-2 border-dashed border-gray-700 rounded-xl p-6 text-center hover:border-purple-500 transition-colors cursor-pointer"
                onClick={() => document.getElementById('image-upload-audio')?.click()}
              >
                {imagePreview ? (
                  <img
                    src={imagePreview}
                    alt="Preview"
                    className="max-h-48 mx-auto rounded-lg"
                  />
                ) : (
                  <div className="space-y-2">
                    <Upload className="w-10 h-10 mx-auto text-gray-500" />
                    <p className="text-gray-400">Click to upload an image</p>
                  </div>
                )}
                <input
                  id="image-upload-audio"
                  type="file"
                  accept="image/*"
                  onChange={handleImageChange}
                  className="hidden"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Animation Model
              </label>
              <select
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
              >
                <option value="echomimic">EchoMimic V3</option>
                <option value="latentsync">LatentSync</option>
                <option value="hallo3">Hallo3</option>
              </select>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Audio File
              </label>
              <div
                className="border-2 border-dashed border-gray-700 rounded-xl p-6 text-center hover:border-purple-500 transition-colors cursor-pointer"
                onClick={() => document.getElementById('audio-upload')?.click()}
              >
                {audioName ? (
                  <div className="space-y-2">
                    <Music className="w-10 h-10 mx-auto text-purple-400" />
                    <p className="text-white">{audioName}</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    <Music className="w-10 h-10 mx-auto text-gray-500" />
                    <p className="text-gray-400">Click to upload audio (MP3, WAV)</p>
                  </div>
                )}
                <input
                  id="audio-upload"
                  type="file"
                  accept="audio/*"
                  onChange={handleAudioChange}
                  className="hidden"
                />
              </div>
            </div>
          </div>
        </div>

        <button
          type="submit"
          disabled={loading || !audio || !image}
          className="w-full bg-gradient-to-r from-purple-500 to-pink-500 text-white font-medium py-3 rounded-xl hover:opacity-90 transition-opacity disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" />
              Generating... {progress}%
            </>
          ) : (
            <>
              <Play className="w-5 h-5" />
              Generate Video
            </>
          )}
        </button>
      </form>

      {error && (
        <div className="bg-red-500/10 border border-red-500/50 rounded-xl p-4 text-red-400">
          {error}
        </div>
      )}

      {videoUrl && (
        <div className="space-y-4">
          <h3 className="text-lg font-semibold text-white">Generated Video</h3>
          <video
            src={videoUrl}
            controls
            className="w-full rounded-xl"
          />
          <a
            href={videoUrl}
            download
            className="inline-flex items-center gap-2 bg-gray-800 hover:bg-gray-700 text-white px-4 py-2 rounded-lg transition-colors"
          >
            <Download className="w-4 h-4" />
            Download Video
          </a>
        </div>
      )}
    </div>
  );
}

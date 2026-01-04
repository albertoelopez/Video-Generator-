import { useState, useRef, useEffect } from 'react';
import { Play, Loader2, Download, Film, Music } from 'lucide-react';
import { generateLipSync, getJobStatus, JobStatus } from '../api';

export default function LipSync() {
  const [video, setVideo] = useState<File | null>(null);
  const [videoPreview, setVideoPreview] = useState<string | null>(null);
  const [audio, setAudio] = useState<File | null>(null);
  const [audioName, setAudioName] = useState<string | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<JobStatus | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const videoInputRef = useRef<HTMLInputElement>(null);
  const audioInputRef = useRef<HTMLInputElement>(null);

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

  const handleVideoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setVideo(file);
      const url = URL.createObjectURL(file);
      setVideoPreview(url);
    }
  };

  const handleAudioChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setAudio(file);
      setAudioName(file.name);
    }
  };

  const handleSubmit = async () => {
    if (!video || !audio) {
      setError('Please provide both a video and audio file');
      return;
    }

    setIsLoading(true);
    setError(null);
    setJobStatus(null);

    try {
      const result = await generateLipSync(video, audio);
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
          <label className="block text-sm font-medium text-gray-300 mb-2">Input Video</label>
          <div
            onClick={() => videoInputRef.current?.click()}
            className="border-2 border-dashed border-gray-700 rounded-xl p-4 text-center cursor-pointer hover:border-purple-500 transition-colors"
          >
            {videoPreview ? (
              <video
                src={videoPreview}
                className="max-h-48 mx-auto rounded-lg"
                controls
              />
            ) : (
              <div className="text-gray-500 py-8">
                <Film className="w-12 h-12 mx-auto mb-3" />
                <p>Click to upload video</p>
              </div>
            )}
          </div>
          <input
            ref={videoInputRef}
            type="file"
            accept="video/*"
            onChange={handleVideoChange}
            className="hidden"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">New Audio</label>
          <div
            onClick={() => audioInputRef.current?.click()}
            className="border-2 border-dashed border-gray-700 rounded-xl p-6 text-center cursor-pointer hover:border-purple-500 transition-colors"
          >
            {audioName ? (
              <div className="flex items-center justify-center gap-3 text-purple-400">
                <Music className="w-8 h-8" />
                <span>{audioName}</span>
              </div>
            ) : (
              <div className="text-gray-500">
                <Music className="w-12 h-12 mx-auto mb-3" />
                <p>Click to upload new audio</p>
              </div>
            )}
          </div>
          <input
            ref={audioInputRef}
            type="file"
            accept="audio/*"
            onChange={handleAudioChange}
            className="hidden"
          />
        </div>

        <div className="bg-gray-800/50 rounded-xl p-4 text-sm text-gray-400">
          <p className="font-medium text-gray-300 mb-2">How it works:</p>
          <ul className="list-disc list-inside space-y-1">
            <li>Upload a video with a person speaking</li>
            <li>Upload new audio to replace the original</li>
            <li>AI will re-sync the lips to match the new audio</li>
          </ul>
        </div>

        {error && (
          <div className="bg-red-500/20 border border-red-500 text-red-400 px-4 py-3 rounded-xl">
            {error}
          </div>
        )}

        <button
          onClick={handleSubmit}
          disabled={isLoading || !video || !audio}
          className="w-full bg-gradient-to-r from-purple-500 to-pink-500 text-white font-semibold py-3 px-6 rounded-xl hover:opacity-90 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {isLoading ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" />
              Processing...
            </>
          ) : (
            <>
              <Play className="w-5 h-5" />
              Sync Lips
            </>
          )}
        </button>
      </div>

      <div className="space-y-6">
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">Synced Video</label>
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
                <p>Synced video will appear here</p>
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

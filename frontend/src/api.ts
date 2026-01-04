import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
});

export interface JobStatus {
  job_id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  message: string;
  video_url?: string;
  audio_url?: string;
  error?: string;
  created_at: string;
  completed_at?: string;
}

export interface Animator {
  id: string;
  name: string;
  description: string;
}

export const getAnimators = async (): Promise<Animator[]> => {
  const response = await api.get('/animators');
  return response.data.animators;
};

export const generateTextToVideo = async (
  image: File,
  text: string,
  animator: string = 'auto',
  emotion: number = 1.0,
  enhancePrompt: boolean = true,
  scenePrompt?: string
): Promise<{ job_id: string }> => {
  const formData = new FormData();
  formData.append('image', image);
  formData.append('text', text);
  formData.append('animator', animator);
  formData.append('emotion', emotion.toString());
  formData.append('enhance_prompt', enhancePrompt.toString());
  if (scenePrompt) {
    formData.append('scene_prompt', scenePrompt);
  }

  const response = await api.post('/generate/text-to-video', formData);
  return response.data;
};

export const generateAudioToVideo = async (
  image: File,
  audio: File,
  animator: string = 'auto',
  scenePrompt?: string
): Promise<{ job_id: string }> => {
  const formData = new FormData();
  formData.append('image', image);
  formData.append('audio', audio);
  formData.append('animator', animator);
  if (scenePrompt) {
    formData.append('scene_prompt', scenePrompt);
  }

  const response = await api.post('/generate/audio-to-video', formData);
  return response.data;
};

export const generateLipSync = async (
  video: File,
  audio: File
): Promise<{ job_id: string }> => {
  const formData = new FormData();
  formData.append('video', video);
  formData.append('audio', audio);

  const response = await api.post('/generate/lip-sync', formData);
  return response.data;
};

export const getJobStatus = async (jobId: string): Promise<JobStatus> => {
  const response = await api.get(`/jobs/${jobId}`);
  return response.data;
};

export const getFileUrl = (filename: string): string => {
  return `/api/files/${filename}`;
};

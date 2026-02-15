import type {
  AnalyzeResponse,
  ContactRequest,
  ContactResponse,
  CreateReportRequest,
  CreateReportResponse,
  HealthResponse,
  PetType,
  SearchPetsRequest,
  SearchPetsResponse,
} from '@findmypet/shared';
import { API_CONFIG } from '../config';

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  timeoutMs = API_CONFIG.TIMEOUT_MS
): Promise<T> {
  const url = `${API_CONFIG.BASE_URL}${path}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...init,
      signal: controller.signal,
    });

    const data = await response.json().catch(() => null);
    if (!response.ok) {
      const msg =
        (data && typeof data === 'object' && 'error' in data && String(data.error)) ||
        (data && typeof data === 'object' && 'message' in data && String(data.message)) ||
        `Request failed (${response.status})`;
      throw new Error(msg);
    }
    return data as T;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new Error('Request timed out. Please try again.');
    }
    if (error instanceof Error) {
      throw error;
    }
    throw new Error('An unexpected network error occurred.');
  } finally {
    clearTimeout(timer);
  }
}

const apiService = {
  getHealth(): Promise<HealthResponse> {
    return requestJson<HealthResponse>('/api/health');
  },

  analyzePhotos(files: File[], petType: PetType): Promise<AnalyzeResponse> {
    const formData = new FormData();
    formData.append('petType', petType);
    files.forEach((file) => {
      formData.append('files', file);
    });
    return requestJson<AnalyzeResponse>('/api/pets/analyze', {
      method: 'POST',
      body: formData,
    });
  },

  searchPets(payload: SearchPetsRequest): Promise<SearchPetsResponse> {
    return requestJson<SearchPetsResponse>('/api/pets/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  },

  createPetReport(payload: CreateReportRequest): Promise<CreateReportResponse> {
    return requestJson<CreateReportResponse>('/api/pets/reports', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  },

  submitContact(payload: ContactRequest): Promise<ContactResponse> {
    return requestJson<ContactResponse>('/api/contact', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  },
};

export default apiService;

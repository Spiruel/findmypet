import {
  AnalyzeResponseSchema,
  EmbedResponseSchema,
  type AnalyzeResponse,
  type EmbedResponse,
  type PetType,
  type SelectedImagePayload,
} from '@findmypet/shared';

export interface MlHealthStatus {
  ok: boolean;
  backend?: string;
  device?: string;
  error?: string;
}

export interface MlUploadFile {
  buffer: Buffer;
  filename: string;
  contentType: string;
}

export interface MlClient {
  health(): Promise<MlHealthStatus>;
  detectAndAlign(files: MlUploadFile[], petType: PetType): Promise<AnalyzeResponse>;
  embed(images: SelectedImagePayload[], petType: PetType): Promise<EmbedResponse>;
}

export class HttpMlClient implements MlClient {
  private readonly baseUrl: string;
  private readonly timeoutMs: number;

  constructor(baseUrl: string, timeoutMs = 60_000) {
    this.baseUrl = baseUrl.replace(/\/+$/, '');
    this.timeoutMs = timeoutMs;
  }

  async health(): Promise<MlHealthStatus> {
    try {
      const response = await fetch(`${this.baseUrl}/health`, {
        signal: AbortSignal.timeout(Math.min(this.timeoutMs, 5_000)),
      });
      if (!response.ok) {
        return { ok: false, error: `ML service returned HTTP ${response.status}` };
      }
      const data = (await response.json()) as {
        status?: string;
        backend?: string;
        device?: string;
      };
      return {
        ok: data.status === 'ok',
        backend: data.backend,
        device: data.device,
        error: data.status === 'ok' ? undefined : `ML status: ${data.status ?? 'unknown'}`,
      };
    } catch (error) {
      return {
        ok: false,
        error: error instanceof Error ? error.message : 'Failed to reach ML service',
      };
    }
  }

  async detectAndAlign(files: MlUploadFile[], petType: PetType): Promise<AnalyzeResponse> {
    const form = new FormData();
    form.append('pet_type', petType);
    for (const file of files) {
      const blob = new Blob([new Uint8Array(file.buffer)], {
        type: file.contentType || 'image/jpeg',
      });
      form.append('files', blob, file.filename);
    }

    const response = await fetch(`${this.baseUrl}/v1/detect-and-align`, {
      method: 'POST',
      body: form,
      signal: AbortSignal.timeout(this.timeoutMs),
    });

    if (!response.ok) {
      const text = await response.text();
      throw new Error(`ML detect-and-align failed (${response.status}): ${text}`);
    }

    const json = await response.json();
    return AnalyzeResponseSchema.parse(json);
  }

  async embed(images: SelectedImagePayload[], petType: PetType): Promise<EmbedResponse> {
    const response = await fetch(`${this.baseUrl}/v1/embed`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ petType, images }),
      signal: AbortSignal.timeout(this.timeoutMs),
    });

    if (!response.ok) {
      const text = await response.text();
      throw new Error(`ML embed failed (${response.status}): ${text}`);
    }

    const json = await response.json();
    return EmbedResponseSchema.parse(json);
  }
}

import { useAuthStore } from '../stores/auth';

export type ApiResult<T> = {
  data: T;
  requestId: string;
};

function getHeaders(): HeadersInit {
  const headers: HeadersInit = { accept: 'application/json' };
  // Access store outside of setup requires using Pinia instance if not careful,
  // but since API calls usually happen after app mount, this is safe in most contexts.
  const authStore = useAuthStore();
  if (authStore.token) {
    headers['Authorization'] = `Bearer ${authStore.token}`;
  }
  return headers;
}

async function handleResponse<T>(response: Response): Promise<ApiResult<T>> {
  if (response.status === 401 || response.status === 403) {
    const authStore = useAuthStore();
    authStore.clearToken();
    // Normally would dispatch event or router.push('/login') here.
    // For now we just throw, and let views handle the redirect or rely on router guards on reload.
    throw new Error(`Unauthorized (status ${response.status})`);
  }
  if (!response.ok) {
    throw new Error(`API request failed with status ${response.status}`);
  }
  
  // 204 No Content handling
  if (response.status === 204) {
    return {
      data: {} as T,
      requestId: response.headers.get('x-request-id') ?? 'local-request',
    };
  }

  const contentType = response.headers.get('content-type') || '';
  const data = contentType.includes('application/json') 
    ? await response.json() 
    : await response.text();

  return {
    data: data as T,
    requestId: response.headers.get('x-request-id') ?? 'local-request',
  };
}

export async function getJson<T>(path: string): Promise<ApiResult<T>> {
  const response = await fetch(path, { 
    method: 'GET',
    headers: getHeaders() 
  });
  return handleResponse<T>(response);
}

export async function postJson<T, P = any>(path: string, payload: P): Promise<ApiResult<T>> {
  const headers = getHeaders() as Record<string, string>;
  headers['Content-Type'] = 'application/json';
  
  const response = await fetch(path, {
    method: 'POST',
    headers,
    body: JSON.stringify(payload)
  });
  return handleResponse<T>(response);
}

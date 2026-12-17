import { useQuery } from '@tanstack/react-query';

import { POLL_INTERVAL_MS } from '../config';
import { api } from './client';
import type { Failure, Page, Upload } from './types';

export function useUpload(id: number) {
  return useQuery({
    queryKey: ['upload', id],
    queryFn: () => api<Upload>(`/uploads/${id}/`),
    // Keep asking while the worker has not finished; stop once there is a final answer.
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === 'queued' || status === 'running' ? POLL_INTERVAL_MS : false;
    },
  });
}

export function useUploads(page: number) {
  return useQuery({
    queryKey: ['uploads', page],
    queryFn: () => api<Page<Upload>>(`/uploads/?page=${page}`),
  });
}

export function useFailures(id: number, page: number) {
  return useQuery({
    queryKey: ['failures', id, page],
    queryFn: () => api<Page<Failure>>(`/uploads/${id}/failures/?page=${page}`),
  });
}

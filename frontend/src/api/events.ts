import { keepPreviousData, useQuery } from '@tanstack/react-query';

import { api } from './client';
import type { EventDetail, EventPage, Facets } from './types';

/** `search` is the page's own query string, so the URL is the single source of truth. */
export function useEvents(search: string) {
  return useQuery({
    queryKey: ['events', search],
    queryFn: () => api<EventPage>(`/events/${search ? `?${search}` : ''}`),
    placeholderData: keepPreviousData,
    retry: false,
  });
}

export function useEvent(id: number) {
  return useQuery({
    queryKey: ['event', id],
    queryFn: () => api<EventDetail>(`/events/${id}/`),
    retry: false,
  });
}

export function useFacets() {
  return useQuery({
    queryKey: ['facets'],
    queryFn: () => api<Facets>('/events/facets/'),
    staleTime: 5 * 60 * 1000,
  });
}

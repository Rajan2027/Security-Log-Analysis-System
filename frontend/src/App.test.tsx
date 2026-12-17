import { screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { analyst, mockApi, ok, error, renderApp } from './test/utils';

afterEach(() => vi.unstubAllGlobals());

describe('App shell (signed in)', () => {
  it('renders the start page with a single h1 and a main landmark', async () => {
    mockApi({ 'GET /auth/me/': ok({ user: analyst }) });
    renderApp('/');
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(
      'Security Log Analysis System',
    );
    expect(screen.getByRole('main')).toBeInTheDocument();
  });

  it('provides a skip link that targets the main landmark', async () => {
    mockApi({ 'GET /auth/me/': ok({ user: analyst }) });
    renderApp('/');
    await screen.findByRole('heading', { level: 1 });
    expect(screen.getByRole('link', { name: 'Skip to main content' })).toHaveAttribute(
      'href',
      '#main',
    );
  });

  it('does not present any fabricated security data', async () => {
    mockApi({ 'GET /auth/me/': ok({ user: analyst }) });
    renderApp('/');
    expect(await screen.findByText(/Detection and alerting do not exist yet/)).toBeVisible();
  });

  it('shows a not-found page for unknown routes', async () => {
    mockApi({ 'GET /auth/me/': error(401, 'not_authenticated') });
    renderApp('/does-not-exist');
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent('Page not found');
  });
});

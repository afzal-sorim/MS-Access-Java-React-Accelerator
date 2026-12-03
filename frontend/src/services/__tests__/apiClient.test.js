import { describe, it, expect, vi, beforeEach } from 'vitest';
import axios from 'axios';
import apiClient, { ApiError } from '../apiClient';

vi.mock('axios', () => {
  const mockAxios = {
    create: vi.fn(() => mockAxios),
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    interceptors: {
      request: { use: vi.fn() },
      response: { use: vi.fn() },
    },
  };
  return { default: mockAxios };
});

describe('ApiError', () => {
  it('stores message and status', () => {
    const err = new ApiError('Not Found', 404);
    expect(err.message).toBe('Not Found');
    expect(err.status).toBe(404);
    expect(err.name).toBe('ApiError');
    expect(err).toBeInstanceOf(Error);
  });
});

describe('apiClient module', () => {
  it('exports a configured axios instance', () => {
    expect(apiClient).toBeDefined();
    expect(axios.create).toHaveBeenCalledWith(
      expect.objectContaining({
        timeout: 15000,
        headers: expect.objectContaining({ 'Content-Type': 'application/json' }),
      }),
    );
  });

  it('sets up request and response interceptors', () => {
    expect(apiClient.interceptors.request.use).toHaveBeenCalled();
    expect(apiClient.interceptors.response.use).toHaveBeenCalled();
  });
});

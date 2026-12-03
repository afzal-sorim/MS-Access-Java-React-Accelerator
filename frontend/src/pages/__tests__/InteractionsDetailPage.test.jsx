import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import * as service from '../../services/TblInteractionsService';
import InteractionsDetailPage from '../InteractionsDetailPage';
import InteractionsDetailFormPage from '../InteractionsDetailFormPage';

vi.mock('../../services/TblInteractionsService', () => ({
  getAll: vi.fn(() => Promise.resolve([])),
  getById: vi.fn(() => Promise.resolve(undefined)),
  create: vi.fn(() => Promise.resolve({})),
  update: vi.fn(() => Promise.resolve({})),
  remove: vi.fn(() => Promise.resolve(undefined)),
}));

const SAMPLE_ROWS = [{ id: 1 }, { id: 2 }];

function renderAt(url, pattern, element) {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path={pattern} element={element} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('InteractionsDetail pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('InteractionsDetailPage (list)', () => {
    it('renders and loads records through the service', async () => {
      service.getAll.mockResolvedValue(SAMPLE_ROWS);
      const { container } = renderAt('/interactions-detail', '/interactions-detail', <InteractionsDetailPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service returns no records', async () => {
      service.getAll.mockResolvedValue([]);
      const { container } = renderAt('/interactions-detail', '/interactions-detail', <InteractionsDetailPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service fails', async () => {
      service.getAll.mockRejectedValue(new Error('Network error'));
      const { container } = renderAt('/interactions-detail', '/interactions-detail', <InteractionsDetailPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).toBeInTheDocument();
    });
  });
  describe('InteractionsDetailFormPage (form)', () => {
    it('renders an empty form for a new record without fetching', () => {
      const { container } = renderAt('/interactions-detail/new', '/interactions-detail/new', <InteractionsDetailFormPage />);
      expect(container).not.toBeEmptyDOMElement();
      expect(service.getById).not.toHaveBeenCalled();
    });

    it('loads the existing record in edit mode', async () => {
      service.getById.mockResolvedValue(SAMPLE_ROWS[0]);
      renderAt('/interactions-detail/1', '/interactions-detail/:id', <InteractionsDetailFormPage />);
      await waitFor(() => expect(service.getById).toHaveBeenCalledWith('1'));
    });
  });
});

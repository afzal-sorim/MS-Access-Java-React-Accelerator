import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import * as service from '../../services/TblStatesService';
import StatesListPage from '../StatesListPage';
import StatesListFormPage from '../StatesListFormPage';

vi.mock('../../services/TblStatesService', () => ({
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

describe('StatesList pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('StatesListPage (list)', () => {
    it('renders and loads records through the service', async () => {
      service.getAll.mockResolvedValue(SAMPLE_ROWS);
      const { container } = renderAt('/states-list', '/states-list', <StatesListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service returns no records', async () => {
      service.getAll.mockResolvedValue([]);
      const { container } = renderAt('/states-list', '/states-list', <StatesListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service fails', async () => {
      service.getAll.mockRejectedValue(new Error('Network error'));
      const { container } = renderAt('/states-list', '/states-list', <StatesListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).toBeInTheDocument();
    });
  });
  describe('StatesListFormPage (form)', () => {
    it('renders an empty form for a new record without fetching', () => {
      const { container } = renderAt('/states-list/new', '/states-list/new', <StatesListFormPage />);
      expect(container).not.toBeEmptyDOMElement();
      expect(service.getById).not.toHaveBeenCalled();
    });

    it('loads the existing record in edit mode', async () => {
      service.getById.mockResolvedValue(SAMPLE_ROWS[0]);
      renderAt('/states-list/1', '/states-list/:id', <StatesListFormPage />);
      await waitFor(() => expect(service.getById).toHaveBeenCalledWith('1'));
    });
  });
});

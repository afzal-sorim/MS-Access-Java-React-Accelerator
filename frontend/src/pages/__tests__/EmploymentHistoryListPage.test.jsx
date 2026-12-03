import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import * as service from '../../services/TblEmploymentHistoryService';
import EmploymentHistoryListPage from '../EmploymentHistoryListPage';
import EmploymentHistoryListFormPage from '../EmploymentHistoryListFormPage';

vi.mock('../../services/TblEmploymentHistoryService', () => ({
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

describe('EmploymentHistoryList pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('EmploymentHistoryListPage (list)', () => {
    it('renders and loads records through the service', async () => {
      service.getAll.mockResolvedValue(SAMPLE_ROWS);
      const { container } = renderAt('/employment-history-list', '/employment-history-list', <EmploymentHistoryListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service returns no records', async () => {
      service.getAll.mockResolvedValue([]);
      const { container } = renderAt('/employment-history-list', '/employment-history-list', <EmploymentHistoryListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service fails', async () => {
      service.getAll.mockRejectedValue(new Error('Network error'));
      const { container } = renderAt('/employment-history-list', '/employment-history-list', <EmploymentHistoryListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).toBeInTheDocument();
    });
  });
  describe('EmploymentHistoryListFormPage (form)', () => {
    it('renders an empty form for a new record without fetching', () => {
      const { container } = renderAt('/employment-history-list/new', '/employment-history-list/new', <EmploymentHistoryListFormPage />);
      expect(container).not.toBeEmptyDOMElement();
      expect(service.getById).not.toHaveBeenCalled();
    });

    it('loads the existing record in edit mode', async () => {
      service.getById.mockResolvedValue(SAMPLE_ROWS[0]);
      renderAt('/employment-history-list/1', '/employment-history-list/:id', <EmploymentHistoryListFormPage />);
      await waitFor(() => expect(service.getById).toHaveBeenCalledWith('1'));
    });
  });
});

import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import * as service from '../../services/TblGroupsService';
import GroupsListPage from '../GroupsListPage';
import GroupsListFormPage from '../GroupsListFormPage';

vi.mock('../../services/TblGroupsService', () => ({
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

describe('GroupsList pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('GroupsListPage (list)', () => {
    it('renders and loads records through the service', async () => {
      service.getAll.mockResolvedValue(SAMPLE_ROWS);
      const { container } = renderAt('/groups-list', '/groups-list', <GroupsListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service returns no records', async () => {
      service.getAll.mockResolvedValue([]);
      const { container } = renderAt('/groups-list', '/groups-list', <GroupsListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service fails', async () => {
      service.getAll.mockRejectedValue(new Error('Network error'));
      const { container } = renderAt('/groups-list', '/groups-list', <GroupsListPage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).toBeInTheDocument();
    });
  });
  describe('GroupsListFormPage (form)', () => {
    it('renders an empty form for a new record without fetching', () => {
      const { container } = renderAt('/groups-list/new', '/groups-list/new', <GroupsListFormPage />);
      expect(container).not.toBeEmptyDOMElement();
      expect(service.getById).not.toHaveBeenCalled();
    });

    it('loads the existing record in edit mode', async () => {
      service.getById.mockResolvedValue(SAMPLE_ROWS[0]);
      renderAt('/groups-list/1', '/groups-list/:id', <GroupsListFormPage />);
      await waitFor(() => expect(service.getById).toHaveBeenCalledWith('1'));
    });
  });
});

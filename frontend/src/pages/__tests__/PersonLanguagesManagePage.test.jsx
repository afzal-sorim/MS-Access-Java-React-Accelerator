import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import * as service from '../../services/TblPersonLanguagesService';
import PersonLanguagesManagePage from '../PersonLanguagesManagePage';
import PersonLanguagesManageFormPage from '../PersonLanguagesManageFormPage';

vi.mock('../../services/TblPersonLanguagesService', () => ({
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

describe('PersonLanguagesManage pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('PersonLanguagesManagePage (list)', () => {
    it('renders and loads records through the service', async () => {
      service.getAll.mockResolvedValue(SAMPLE_ROWS);
      const { container } = renderAt('/person-languages-manage', '/person-languages-manage', <PersonLanguagesManagePage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service returns no records', async () => {
      service.getAll.mockResolvedValue([]);
      const { container } = renderAt('/person-languages-manage', '/person-languages-manage', <PersonLanguagesManagePage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).not.toBeEmptyDOMElement();
    });

    it('renders without crashing when the service fails', async () => {
      service.getAll.mockRejectedValue(new Error('Network error'));
      const { container } = renderAt('/person-languages-manage', '/person-languages-manage', <PersonLanguagesManagePage />);
      await waitFor(() => expect(service.getAll).toHaveBeenCalled());
      expect(container).toBeInTheDocument();
    });
  });
  describe('PersonLanguagesManageFormPage (form)', () => {
    it('renders an empty form for a new record without fetching', () => {
      const { container } = renderAt('/person-languages-manage/new', '/person-languages-manage/new', <PersonLanguagesManageFormPage />);
      expect(container).not.toBeEmptyDOMElement();
      expect(service.getById).not.toHaveBeenCalled();
    });

    it('loads the existing record in edit mode', async () => {
      service.getById.mockResolvedValue(SAMPLE_ROWS[0]);
      renderAt('/person-languages-manage/1', '/person-languages-manage/:id', <PersonLanguagesManageFormPage />);
      await waitFor(() => expect(service.getById).toHaveBeenCalledWith('1'));
    });
  });
});

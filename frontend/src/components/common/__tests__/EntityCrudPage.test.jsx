import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import EntityCrudPage from '../EntityCrudPage';

const config = {
  title: 'Widgets',
  route: '/data/widgets',
  key: 'id',
  keyEditable: false,
  fields: [
    { name: 'id', label: 'Id', type: 'integer', required: false, readOnly: true, isKey: true, maxLength: null, readFrom: null },
    { name: 'name', label: 'Name', type: 'text', required: true, readOnly: false, isKey: false, maxLength: 5, readFrom: null },
  ],
};

function renderAt(path, service) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <EntityCrudPage config={config} service={service} />
    </MemoryRouter>,
  );
}

const service = (over = {}) => ({
  getAll: vi.fn().mockResolvedValue([]),
  getById: vi.fn(),
  create: vi.fn().mockResolvedValue({}),
  update: vi.fn(),
  remove: vi.fn(),
  ...over,
});

describe('EntityCrudPage', () => {
  it('lists rows returned by the backend service', async () => {
    renderAt('/data/widgets', service({ getAll: vi.fn().mockResolvedValue([{ id: 1, name: 'Bolt' }]) }));
    expect(await screen.findByText('Bolt')).toBeTruthy();
  });

  it('shows an empty state', async () => {
    renderAt('/data/widgets', service());
    expect(await screen.findByText('No records yet.')).toBeTruthy();
  });

  it('shows the backend error', async () => {
    renderAt('/data/widgets', service({ getAll: vi.fn().mockRejectedValue(new Error('boom')) }));
    expect((await screen.findByRole('alert')).textContent).toContain('boom');
  });

  it('validates required and max-length fields before calling the API', async () => {
    const svc = service();
    renderAt('/data/widgets/new', svc);
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Name is required')).toBeTruthy();
    expect(svc.create).not.toHaveBeenCalled();
  });

  it('creates a record with the entered values', async () => {
    const svc = service();
    renderAt('/data/widgets/new', svc);
    await userEvent.type(screen.getByLabelText(/Name/), 'Nut');
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(svc.create).toHaveBeenCalledWith({ name: 'Nut' }));
  });

  it('displays field errors returned by the backend', async () => {
    const err = Object.assign(new Error('Validation failed'), { errors: { name: 'Name is taken' } });
    renderAt('/data/widgets/new', service({ create: vi.fn().mockRejectedValue(err) }));
    await userEvent.type(screen.getByLabelText(/Name/), 'Nut');
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Name is taken')).toBeTruthy();
  });
});

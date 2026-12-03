import { describe, it, expect, vi, beforeEach } from 'vitest';
import apiClient from '../apiClient';
import { getAll, getById, create, update, remove } from '../TblPersonSkillsService';

vi.mock('../apiClient', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe('TblPersonSkillsService', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('getAll', () => {
    it('calls GET /tbl-person-skills', async () => {
      const mockData = [{ id: 1 }, { id: 2 }];
      apiClient.get.mockResolvedValue(mockData);

      const result = await getAll();

      expect(apiClient.get).toHaveBeenCalledWith('/tbl-person-skills');
      expect(result).toEqual(mockData);
    });

    it('propagates backend errors', async () => {
      apiClient.get.mockRejectedValue(new Error('Network error'));

      await expect(getAll()).rejects.toThrow('Network error');
    });
  });

  describe('getById', () => {
    it('calls GET /tbl-person-skills/:id', async () => {
      const mockItem = { id: '42', name: 'Test' };
      apiClient.get.mockResolvedValue(mockItem);

      const result = await getById('42');

      expect(apiClient.get).toHaveBeenCalledWith('/tbl-person-skills/42');
      expect(result).toEqual(mockItem);
    });

    it('propagates backend errors', async () => {
      apiClient.get.mockRejectedValue(new Error('Not found'));

      await expect(getById('42')).rejects.toThrow('Not found');
    });
  });

  describe('create', () => {
    it('calls POST /tbl-person-skills', async () => {
      const newItem = { name: 'New Item' };
      apiClient.post.mockResolvedValue({ id: 1, ...newItem });

      const result = await create(newItem);

      expect(apiClient.post).toHaveBeenCalledWith('/tbl-person-skills', newItem);
      expect(result).toEqual({ id: 1, ...newItem });
    });
  });

  describe('update', () => {
    it('calls PUT /tbl-person-skills/:id', async () => {
      const updateData = { name: 'Updated' };
      apiClient.put.mockResolvedValue({ id: '1', ...updateData });

      const result = await update('1', updateData);

      expect(apiClient.put).toHaveBeenCalledWith('/tbl-person-skills/1', updateData);
      expect(result).toEqual({ id: '1', ...updateData });
    });
  });

  describe('remove', () => {
    it('calls DELETE /tbl-person-skills/:id', async () => {
      apiClient.delete.mockResolvedValue(undefined);

      await remove('1');

      expect(apiClient.delete).toHaveBeenCalledWith('/tbl-person-skills/1');
    });
  });
});

package com.generated.app.service;

import com.generated.app.entity.TblAuditLog;
import com.generated.app.repository.TblAuditLogRepository;
import com.generated.app.repository.TblUsersRepository;
import com.generated.app.dto.TblAuditLogDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblAuditLog operations.
 */
@Service
@Transactional
public class TblAuditLogService {

    @Autowired
    private TblAuditLogRepository tblAuditLogRepository;

    @Autowired
    private TblUsersRepository tblUsersRepository;

    @Transactional(readOnly = true)
    public List<TblAuditLog> findAll() {
        return tblAuditLogRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblAuditLog> findById(Long id) {
        return tblAuditLogRepository.findById(id);
    }

    public TblAuditLog create(TblAuditLogDTO dto) {
        TblAuditLog entity = new TblAuditLog();
        entity.setTableName(dto.getTableName());
        entity.setRecordID(dto.getRecordID());
        entity.setAction(dto.getAction());
        if (dto.getChangedBy() != null) {
            entity.setTblUsers(tblUsersRepository.findById(dto.getChangedBy()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblUsers not found: " + dto.getChangedBy())));
        } else {
            entity.setTblUsers(null);
        }
        entity.setChangeDate(dto.getChangeDate());
        entity.setOldValue(dto.getOldValue());
        entity.setNewValue(dto.getNewValue());
        return tblAuditLogRepository.save(entity);
    }

    public TblAuditLog update(Long id, TblAuditLogDTO dto) {
        TblAuditLog entity = tblAuditLogRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblAuditLog not found: " + id));
        entity.setTableName(dto.getTableName());
        entity.setRecordID(dto.getRecordID());
        entity.setAction(dto.getAction());
        if (dto.getChangedBy() != null) {
            entity.setTblUsers(tblUsersRepository.findById(dto.getChangedBy()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblUsers not found: " + dto.getChangedBy())));
        } else {
            entity.setTblUsers(null);
        }
        entity.setChangeDate(dto.getChangeDate());
        entity.setOldValue(dto.getOldValue());
        entity.setNewValue(dto.getNewValue());
        return tblAuditLogRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblAuditLogRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblAuditLog not found: " + id);
        }
        tblAuditLogRepository.deleteById(id);
    }
}

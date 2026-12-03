package com.generated.app.service;

import com.generated.app.entity.TblTaskStatuses;
import com.generated.app.repository.TblTaskStatusesRepository;
import com.generated.app.dto.TblTaskStatusesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblTaskStatuses operations.
 */
@Service
@Transactional
public class TblTaskStatusesService {

    @Autowired
    private TblTaskStatusesRepository tblTaskStatusesRepository;

    @Transactional(readOnly = true)
    public List<TblTaskStatuses> findAll() {
        return tblTaskStatusesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblTaskStatuses> findById(Long id) {
        return tblTaskStatusesRepository.findById(id);
    }

    public TblTaskStatuses create(TblTaskStatusesDTO dto) {
        TblTaskStatuses entity = new TblTaskStatuses();
        entity.setStatusName(dto.getStatusName());
        return tblTaskStatusesRepository.save(entity);
    }

    public TblTaskStatuses update(Long id, TblTaskStatusesDTO dto) {
        TblTaskStatuses entity = tblTaskStatusesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblTaskStatuses not found: " + id));
        entity.setStatusName(dto.getStatusName());
        return tblTaskStatusesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblTaskStatusesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblTaskStatuses not found: " + id);
        }
        tblTaskStatusesRepository.deleteById(id);
    }
}

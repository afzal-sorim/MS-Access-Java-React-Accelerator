package com.generated.app.service;

import com.generated.app.entity.TblTaskPriorities;
import com.generated.app.repository.TblTaskPrioritiesRepository;
import com.generated.app.dto.TblTaskPrioritiesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblTaskPriorities operations.
 */
@Service
@Transactional
public class TblTaskPrioritiesService {

    @Autowired
    private TblTaskPrioritiesRepository tblTaskPrioritiesRepository;

    @Transactional(readOnly = true)
    public List<TblTaskPriorities> findAll() {
        return tblTaskPrioritiesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblTaskPriorities> findById(Long id) {
        return tblTaskPrioritiesRepository.findById(id);
    }

    public TblTaskPriorities create(TblTaskPrioritiesDTO dto) {
        TblTaskPriorities entity = new TblTaskPriorities();
        entity.setPriorityName(dto.getPriorityName());
        entity.setColor(dto.getColor());
        return tblTaskPrioritiesRepository.save(entity);
    }

    public TblTaskPriorities update(Long id, TblTaskPrioritiesDTO dto) {
        TblTaskPriorities entity = tblTaskPrioritiesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblTaskPriorities not found: " + id));
        entity.setPriorityName(dto.getPriorityName());
        entity.setColor(dto.getColor());
        return tblTaskPrioritiesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblTaskPrioritiesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblTaskPriorities not found: " + id);
        }
        tblTaskPrioritiesRepository.deleteById(id);
    }
}

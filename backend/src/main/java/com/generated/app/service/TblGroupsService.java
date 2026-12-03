package com.generated.app.service;

import com.generated.app.entity.TblGroups;
import com.generated.app.repository.TblGroupsRepository;
import com.generated.app.dto.TblGroupsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblGroups operations.
 */
@Service
@Transactional
public class TblGroupsService {

    @Autowired
    private TblGroupsRepository tblGroupsRepository;

    @Transactional(readOnly = true)
    public List<TblGroups> findAll() {
        return tblGroupsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblGroups> findById(Long id) {
        return tblGroupsRepository.findById(id);
    }

    public TblGroups create(TblGroupsDTO dto) {
        TblGroups entity = new TblGroups();
        entity.setGroupName(dto.getGroupName());
        entity.setDescription(dto.getDescription());
        entity.setIsActive(dto.getIsActive());
        entity.setCreatedDate(dto.getCreatedDate());
        return tblGroupsRepository.save(entity);
    }

    public TblGroups update(Long id, TblGroupsDTO dto) {
        TblGroups entity = tblGroupsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblGroups not found: " + id));
        entity.setGroupName(dto.getGroupName());
        entity.setDescription(dto.getDescription());
        entity.setIsActive(dto.getIsActive());
        entity.setCreatedDate(dto.getCreatedDate());
        return tblGroupsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblGroupsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblGroups not found: " + id);
        }
        tblGroupsRepository.deleteById(id);
    }
}

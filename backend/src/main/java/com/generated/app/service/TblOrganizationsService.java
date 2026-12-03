package com.generated.app.service;

import com.generated.app.entity.TblOrganizations;
import com.generated.app.repository.TblOrganizationsRepository;
import com.generated.app.dto.TblOrganizationsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblOrganizations operations.
 */
@Service
@Transactional
public class TblOrganizationsService {

    @Autowired
    private TblOrganizationsRepository tblOrganizationsRepository;

    @Transactional(readOnly = true)
    public List<TblOrganizations> findAll() {
        return tblOrganizationsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblOrganizations> findById(Long id) {
        return tblOrganizationsRepository.findById(id);
    }

    public TblOrganizations create(TblOrganizationsDTO dto) {
        TblOrganizations entity = new TblOrganizations();
        entity.setOrganizationName(dto.getOrganizationName());
        entity.setIndustry(dto.getIndustry());
        entity.setWebsite(dto.getWebsite());
        if (dto.getParentOrganizationID() != null) {
            entity.setTblOrganizations(tblOrganizationsRepository.findById(dto.getParentOrganizationID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblOrganizations not found: " + dto.getParentOrganizationID())));
        } else {
            entity.setTblOrganizations(null);
        }
        entity.setIsActive(dto.getIsActive());
        entity.setCreatedDate(dto.getCreatedDate());
        return tblOrganizationsRepository.save(entity);
    }

    public TblOrganizations update(Long id, TblOrganizationsDTO dto) {
        TblOrganizations entity = tblOrganizationsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblOrganizations not found: " + id));
        entity.setOrganizationName(dto.getOrganizationName());
        entity.setIndustry(dto.getIndustry());
        entity.setWebsite(dto.getWebsite());
        if (dto.getParentOrganizationID() != null) {
            entity.setTblOrganizations(tblOrganizationsRepository.findById(dto.getParentOrganizationID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblOrganizations not found: " + dto.getParentOrganizationID())));
        } else {
            entity.setTblOrganizations(null);
        }
        entity.setIsActive(dto.getIsActive());
        entity.setCreatedDate(dto.getCreatedDate());
        return tblOrganizationsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblOrganizationsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblOrganizations not found: " + id);
        }
        tblOrganizationsRepository.deleteById(id);
    }
}

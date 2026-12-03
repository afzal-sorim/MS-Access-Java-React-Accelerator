package com.generated.app.service;

import com.generated.app.entity.TblDepartments;
import com.generated.app.repository.TblDepartmentsRepository;
import com.generated.app.repository.TblOrganizationsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.dto.TblDepartmentsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblDepartments operations.
 */
@Service
@Transactional
public class TblDepartmentsService {

    @Autowired
    private TblDepartmentsRepository tblDepartmentsRepository;

    @Autowired
    private TblOrganizationsRepository tblOrganizationsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Transactional(readOnly = true)
    public List<TblDepartments> findAll() {
        return tblDepartmentsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblDepartments> findById(Long id) {
        return tblDepartmentsRepository.findById(id);
    }

    public TblDepartments create(TblDepartmentsDTO dto) {
        TblDepartments entity = new TblDepartments();
        if (dto.getOrganizationID() != null) {
            entity.setTblOrganizations(tblOrganizationsRepository.findById(dto.getOrganizationID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblOrganizations not found: " + dto.getOrganizationID())));
        } else {
            entity.setTblOrganizations(null);
        }
        entity.setDepartmentName(dto.getDepartmentName());
        if (dto.getDepartmentHead() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getDepartmentHead()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getDepartmentHead())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setBudget(dto.getBudget());
        entity.setIsActive(dto.getIsActive());
        return tblDepartmentsRepository.save(entity);
    }

    public TblDepartments update(Long id, TblDepartmentsDTO dto) {
        TblDepartments entity = tblDepartmentsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblDepartments not found: " + id));
        if (dto.getOrganizationID() != null) {
            entity.setTblOrganizations(tblOrganizationsRepository.findById(dto.getOrganizationID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblOrganizations not found: " + dto.getOrganizationID())));
        } else {
            entity.setTblOrganizations(null);
        }
        entity.setDepartmentName(dto.getDepartmentName());
        if (dto.getDepartmentHead() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getDepartmentHead()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getDepartmentHead())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setBudget(dto.getBudget());
        entity.setIsActive(dto.getIsActive());
        return tblDepartmentsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblDepartmentsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblDepartments not found: " + id);
        }
        tblDepartmentsRepository.deleteById(id);
    }
}

package com.generated.app.service;

import com.generated.app.entity.TblEmploymentHistory;
import com.generated.app.repository.TblEmploymentHistoryRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblOrganizationsRepository;
import com.generated.app.repository.TblDepartmentsRepository;
import com.generated.app.repository.TblPositionsRepository;
import com.generated.app.dto.TblEmploymentHistoryDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblEmploymentHistory operations.
 */
@Service
@Transactional
public class TblEmploymentHistoryService {

    @Autowired
    private TblEmploymentHistoryRepository tblEmploymentHistoryRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblOrganizationsRepository tblOrganizationsRepository;

    @Autowired
    private TblDepartmentsRepository tblDepartmentsRepository;

    @Autowired
    private TblPositionsRepository tblPositionsRepository;

    @Transactional(readOnly = true)
    public List<TblEmploymentHistory> findAll() {
        return tblEmploymentHistoryRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblEmploymentHistory> findById(Long id) {
        return tblEmploymentHistoryRepository.findById(id);
    }

    public TblEmploymentHistory create(TblEmploymentHistoryDTO dto) {
        TblEmploymentHistory entity = new TblEmploymentHistory();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getOrganizationID() != null) {
            entity.setTblOrganizations(tblOrganizationsRepository.findById(dto.getOrganizationID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblOrganizations not found: " + dto.getOrganizationID())));
        } else {
            entity.setTblOrganizations(null);
        }
        if (dto.getDepartmentID() != null) {
            entity.setTblDepartments(tblDepartmentsRepository.findById(dto.getDepartmentID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblDepartments not found: " + dto.getDepartmentID())));
        } else {
            entity.setTblDepartments(null);
        }
        if (dto.getPositionID() != null) {
            entity.setTblPositions(tblPositionsRepository.findById(dto.getPositionID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPositions not found: " + dto.getPositionID())));
        } else {
            entity.setTblPositions(null);
        }
        entity.setStartDate(dto.getStartDate());
        entity.setEndDate(dto.getEndDate());
        entity.setEmploymentType(dto.getEmploymentType());
        entity.setSalary(dto.getSalary());
        entity.setTerminationReason(dto.getTerminationReason());
        return tblEmploymentHistoryRepository.save(entity);
    }

    public TblEmploymentHistory update(Long id, TblEmploymentHistoryDTO dto) {
        TblEmploymentHistory entity = tblEmploymentHistoryRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblEmploymentHistory not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getOrganizationID() != null) {
            entity.setTblOrganizations(tblOrganizationsRepository.findById(dto.getOrganizationID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblOrganizations not found: " + dto.getOrganizationID())));
        } else {
            entity.setTblOrganizations(null);
        }
        if (dto.getDepartmentID() != null) {
            entity.setTblDepartments(tblDepartmentsRepository.findById(dto.getDepartmentID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblDepartments not found: " + dto.getDepartmentID())));
        } else {
            entity.setTblDepartments(null);
        }
        if (dto.getPositionID() != null) {
            entity.setTblPositions(tblPositionsRepository.findById(dto.getPositionID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPositions not found: " + dto.getPositionID())));
        } else {
            entity.setTblPositions(null);
        }
        entity.setStartDate(dto.getStartDate());
        entity.setEndDate(dto.getEndDate());
        entity.setEmploymentType(dto.getEmploymentType());
        entity.setSalary(dto.getSalary());
        entity.setTerminationReason(dto.getTerminationReason());
        return tblEmploymentHistoryRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblEmploymentHistoryRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblEmploymentHistory not found: " + id);
        }
        tblEmploymentHistoryRepository.deleteById(id);
    }
}

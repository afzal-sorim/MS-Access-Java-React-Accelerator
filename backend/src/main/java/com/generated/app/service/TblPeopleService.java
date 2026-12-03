package com.generated.app.service;

import com.generated.app.entity.TblPeople;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblOrganizationsRepository;
import com.generated.app.repository.TblDepartmentsRepository;
import com.generated.app.repository.TblPositionsRepository;
import com.generated.app.dto.TblPeopleDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblPeople operations.
 */
@Service
@Transactional
public class TblPeopleService {

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblOrganizationsRepository tblOrganizationsRepository;

    @Autowired
    private TblDepartmentsRepository tblDepartmentsRepository;

    @Autowired
    private TblPositionsRepository tblPositionsRepository;

    @Transactional(readOnly = true)
    public List<TblPeople> findAll() {
        return tblPeopleRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblPeople> findById(Long id) {
        return tblPeopleRepository.findById(id);
    }

    public TblPeople create(TblPeopleDTO dto) {
        TblPeople entity = new TblPeople();
        entity.setFirstName(dto.getFirstName());
        entity.setLastName(dto.getLastName());
        entity.setMiddleName(dto.getMiddleName());
        entity.setPreferredName(dto.getPreferredName());
        entity.setDateOfBirth(dto.getDateOfBirth());
        entity.setGender(dto.getGender());
        entity.setNationalID(dto.getNationalID());
        entity.setMaritalStatus(dto.getMaritalStatus());
        entity.setPhotoPath(dto.getPhotoPath());
        entity.setJobTitle(dto.getJobTitle());
        entity.setHireDate(dto.getHireDate());
        entity.setIsActive(dto.getIsActive());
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
        if (dto.getManagerID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getManagerID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getManagerID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setNotes(dto.getNotes());
        entity.setCreatedDate(dto.getCreatedDate());
        entity.setModifiedDate(dto.getModifiedDate());
        return tblPeopleRepository.save(entity);
    }

    public TblPeople update(Long id, TblPeopleDTO dto) {
        TblPeople entity = tblPeopleRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPeople not found: " + id));
        entity.setFirstName(dto.getFirstName());
        entity.setLastName(dto.getLastName());
        entity.setMiddleName(dto.getMiddleName());
        entity.setPreferredName(dto.getPreferredName());
        entity.setDateOfBirth(dto.getDateOfBirth());
        entity.setGender(dto.getGender());
        entity.setNationalID(dto.getNationalID());
        entity.setMaritalStatus(dto.getMaritalStatus());
        entity.setPhotoPath(dto.getPhotoPath());
        entity.setJobTitle(dto.getJobTitle());
        entity.setHireDate(dto.getHireDate());
        entity.setIsActive(dto.getIsActive());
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
        if (dto.getManagerID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getManagerID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getManagerID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setNotes(dto.getNotes());
        entity.setCreatedDate(dto.getCreatedDate());
        entity.setModifiedDate(dto.getModifiedDate());
        return tblPeopleRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblPeopleRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPeople not found: " + id);
        }
        tblPeopleRepository.deleteById(id);
    }
}

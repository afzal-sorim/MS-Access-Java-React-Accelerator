package com.generated.app.service;

import com.generated.app.entity.TblPositions;
import com.generated.app.repository.TblPositionsRepository;
import com.generated.app.repository.TblDepartmentsRepository;
import com.generated.app.dto.TblPositionsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblPositions operations.
 */
@Service
@Transactional
public class TblPositionsService {

    @Autowired
    private TblPositionsRepository tblPositionsRepository;

    @Autowired
    private TblDepartmentsRepository tblDepartmentsRepository;

    @Transactional(readOnly = true)
    public List<TblPositions> findAll() {
        return tblPositionsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblPositions> findById(Long id) {
        return tblPositionsRepository.findById(id);
    }

    public TblPositions create(TblPositionsDTO dto) {
        TblPositions entity = new TblPositions();
        if (dto.getDepartmentID() != null) {
            entity.setTblDepartments(tblDepartmentsRepository.findById(dto.getDepartmentID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblDepartments not found: " + dto.getDepartmentID())));
        } else {
            entity.setTblDepartments(null);
        }
        entity.setPositionTitle(dto.getPositionTitle());
        entity.setMinSalary(dto.getMinSalary());
        entity.setMaxSalary(dto.getMaxSalary());
        entity.setIsActive(dto.getIsActive());
        return tblPositionsRepository.save(entity);
    }

    public TblPositions update(Long id, TblPositionsDTO dto) {
        TblPositions entity = tblPositionsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPositions not found: " + id));
        if (dto.getDepartmentID() != null) {
            entity.setTblDepartments(tblDepartmentsRepository.findById(dto.getDepartmentID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblDepartments not found: " + dto.getDepartmentID())));
        } else {
            entity.setTblDepartments(null);
        }
        entity.setPositionTitle(dto.getPositionTitle());
        entity.setMinSalary(dto.getMinSalary());
        entity.setMaxSalary(dto.getMaxSalary());
        entity.setIsActive(dto.getIsActive());
        return tblPositionsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblPositionsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPositions not found: " + id);
        }
        tblPositionsRepository.deleteById(id);
    }
}

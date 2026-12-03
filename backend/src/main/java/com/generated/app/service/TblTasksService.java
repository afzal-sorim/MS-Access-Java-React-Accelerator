package com.generated.app.service;

import com.generated.app.entity.TblTasks;
import com.generated.app.repository.TblTasksRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblTaskPrioritiesRepository;
import com.generated.app.repository.TblTaskStatusesRepository;
import com.generated.app.repository.TblUsersRepository;
import com.generated.app.dto.TblTasksDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblTasks operations.
 */
@Service
@Transactional
public class TblTasksService {

    @Autowired
    private TblTasksRepository tblTasksRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblTaskPrioritiesRepository tblTaskPrioritiesRepository;

    @Autowired
    private TblTaskStatusesRepository tblTaskStatusesRepository;

    @Autowired
    private TblUsersRepository tblUsersRepository;

    @Transactional(readOnly = true)
    public List<TblTasks> findAll() {
        return tblTasksRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblTasks> findById(Long id) {
        return tblTasksRepository.findById(id);
    }

    public TblTasks create(TblTasksDTO dto) {
        TblTasks entity = new TblTasks();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setTitle(dto.getTitle());
        entity.setDescription(dto.getDescription());
        entity.setDueDate(dto.getDueDate());
        if (dto.getPriorityID() != null) {
            entity.setTblTaskPriorities(tblTaskPrioritiesRepository.findById(dto.getPriorityID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblTaskPriorities not found: " + dto.getPriorityID())));
        } else {
            entity.setTblTaskPriorities(null);
        }
        if (dto.getStatusID() != null) {
            entity.setTblTaskStatuses(tblTaskStatusesRepository.findById(dto.getStatusID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblTaskStatuses not found: " + dto.getStatusID())));
        } else {
            entity.setTblTaskStatuses(null);
        }
        if (dto.getAssignedTo() != null) {
            entity.setTblUsers(tblUsersRepository.findById(dto.getAssignedTo()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblUsers not found: " + dto.getAssignedTo())));
        } else {
            entity.setTblUsers(null);
        }
        entity.setCreatedDate(dto.getCreatedDate());
        entity.setCompletedDate(dto.getCompletedDate());
        return tblTasksRepository.save(entity);
    }

    public TblTasks update(Long id, TblTasksDTO dto) {
        TblTasks entity = tblTasksRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblTasks not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setTitle(dto.getTitle());
        entity.setDescription(dto.getDescription());
        entity.setDueDate(dto.getDueDate());
        if (dto.getPriorityID() != null) {
            entity.setTblTaskPriorities(tblTaskPrioritiesRepository.findById(dto.getPriorityID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblTaskPriorities not found: " + dto.getPriorityID())));
        } else {
            entity.setTblTaskPriorities(null);
        }
        if (dto.getStatusID() != null) {
            entity.setTblTaskStatuses(tblTaskStatusesRepository.findById(dto.getStatusID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblTaskStatuses not found: " + dto.getStatusID())));
        } else {
            entity.setTblTaskStatuses(null);
        }
        if (dto.getAssignedTo() != null) {
            entity.setTblUsers(tblUsersRepository.findById(dto.getAssignedTo()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblUsers not found: " + dto.getAssignedTo())));
        } else {
            entity.setTblUsers(null);
        }
        entity.setCreatedDate(dto.getCreatedDate());
        entity.setCompletedDate(dto.getCompletedDate());
        return tblTasksRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblTasksRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblTasks not found: " + id);
        }
        tblTasksRepository.deleteById(id);
    }
}

package com.generated.app.service;

import com.generated.app.entity.TblUsers;
import com.generated.app.repository.TblUsersRepository;
import com.generated.app.dto.TblUsersDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblUsers operations.
 */
@Service
@Transactional
public class TblUsersService {

    @Autowired
    private TblUsersRepository tblUsersRepository;

    @Transactional(readOnly = true)
    public List<TblUsers> findAll() {
        return tblUsersRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblUsers> findById(Long id) {
        return tblUsersRepository.findById(id);
    }

    public TblUsers create(TblUsersDTO dto) {
        TblUsers entity = new TblUsers();
        entity.setUserName(dto.getUserName());
        entity.setFullName(dto.getFullName());
        entity.setEmailAddress(dto.getEmailAddress());
        entity.setRole(dto.getRole());
        entity.setIsActive(dto.getIsActive());
        return tblUsersRepository.save(entity);
    }

    public TblUsers update(Long id, TblUsersDTO dto) {
        TblUsers entity = tblUsersRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblUsers not found: " + id));
        entity.setUserName(dto.getUserName());
        entity.setFullName(dto.getFullName());
        entity.setEmailAddress(dto.getEmailAddress());
        entity.setRole(dto.getRole());
        entity.setIsActive(dto.getIsActive());
        return tblUsersRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblUsersRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblUsers not found: " + id);
        }
        tblUsersRepository.deleteById(id);
    }
}
